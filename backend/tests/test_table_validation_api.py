from dataclasses import replace
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from app.http import routes
from app.main import app
from app.validation import tables as table_checks


def setup_client(monkeypatch, tmp_path):
    fixture = Path(__file__).parent / 'fixtures' / 'reference.ttl'
    source = tmp_path / 'sample.ttl'
    source.write_text(fixture.read_text(encoding='utf-8'), encoding='utf-8')
    (tmp_path / 'sample.json').write_text('{}', encoding='utf-8')
    monkeypatch.setattr(routes, 'store', routes.DatasetStore(tmp_path))
    return TestClient(app), source


def test_table_errors_and_recheck(monkeypatch, tmp_path):
    client, source = setup_client(monkeypatch, tmp_path)
    convert = table_checks.convert_dataset

    def broken(graph):
        tables = convert(graph)
        table = tables['enrollment']
        tables['enrollment'] = replace(table, values=[[2, -1]], row_entities=table.row_entities[:1])
        tables['membership'] = replace(tables['membership'], column_entities=[])
        return tables

    monkeypatch.setattr(table_checks, 'convert_dataset', broken)
    result = client.post('/api/datasets/sample/validations').json()
    assert not result['passed']
    codes = [issue['code'] for issue in result['issues']]
    assert {'table_rows', 'table_dimensions', 'table_columns', 'non_binary'} <= set(codes)
    invalid = [issue for issue in result['issues'] if issue['code'] == 'non_binary']
    assert [(issue['entity'], issue['source'], issue['target'], issue['value']) for issue in invalid] == [
        ('enrollment', '第 1 列', '第 1 欄', '2'), ('enrollment', '第 1 列', '第 2 欄', '-1')]
    monkeypatch.setattr(table_checks, 'convert_dataset', convert)
    assert client.post('/api/datasets/sample/validations').json()['passed']
    source.write_text('invalid turtle [', encoding='utf-8')
    assert '六張二元表' in client.post('/api/datasets/sample/validations').json()['incomplete']


def test_warnings_preserve_all_people_and_reverse_relation(monkeypatch, tmp_path):
    client, source = setup_client(monkeypatch, tmp_path)
    source.write_text(source.read_text(encoding='utf-8') + '''
<https://example.org/national-science/person/0003> a foaf:Person .
<https://example.org/national-science/person/0004> a foaf:Person .
''', encoding='utf-8')
    result = client.post('/api/datasets/sample/validations').json()
    assert result['passed']
    assert sum(i['code'] == 'missing_name' for i in result['issues']) == 2
    assert sum(i['code'] == 'unrelated' for i in result['issues']) == 2
    tables = client.get('/api/datasets/sample/tables').json()
    for name in ('enrollment', 'teaching', 'membership'):
        assert tables[name]['row_entities'] == tables['people']['row_entities']
        assert tables[name]['values'][-2:] == [[0], [0]]
    assert tables['membership']['values'] == [[1], [0], [0], [0]]


@pytest.mark.parametrize(('name', 'column', 'expected'), [
    ('people', 0, 1), ('courses', 0, 0), ('communities', 0, 1),
    ('enrollment', 0, 1), ('teaching', 0, 0), ('membership', 0, 1),
])
def test_binary_cells_must_match_their_rdf_facts(monkeypatch, tmp_path, name, column, expected):
    client, _ = setup_client(monkeypatch, tmp_path)
    convert = table_checks.convert_dataset

    def flip_cell(graph):
        tables = convert(graph)
        assert tables[name].values[0][column] == expected
        tables[name].values[0][column] = 1 - expected
        return tables

    monkeypatch.setattr(table_checks, 'convert_dataset', flip_cell)
    result = client.post('/api/datasets/sample/validations').json()
    assert not result['passed']
    mismatches = [issue for issue in result['issues'] if issue['code'] == 'table_fact_mismatch']
    assert [(issue['entity'], issue['source'], issue['target'], issue['value'], issue['expected'])
            for issue in mismatches] == [(name, '第 1 列', f'第 {column + 1} 欄', 1 - expected, expected)]


def test_table_generation_failure_is_incomplete(monkeypatch, tmp_path):
    client, _ = setup_client(monkeypatch, tmp_path)
    def fail(graph):
        raise ValueError('conversion failed')
    monkeypatch.setattr(table_checks, 'convert_dataset', fail)
    result = client.post('/api/datasets/sample/validations').json()
    assert not result['passed'] and '六張二元表' in result['incomplete']
    assert any(i['code'] == 'table_generation' for i in result['issues'])


def test_corrected_source_can_be_rechecked(monkeypatch, tmp_path):
    client, source = setup_client(monkeypatch, tmp_path)
    original = source.read_text(encoding='utf-8')
    source.write_text(original + "\n<https://example.org/unknown> ex:field ex:unknown .\n", encoding='utf-8')
    assert not client.post('/api/datasets/sample/validations').json()['passed']
    source.write_text(original, encoding='utf-8')
    result = client.post('/api/datasets/sample/validations').json()
    assert result['passed']
    assert client.get('/api/datasets/sample/validations').json()['latest']['id'] == result['id']


def test_malformed_table_reports_incomplete(monkeypatch, tmp_path):
    client, _ = setup_client(monkeypatch, tmp_path)
    convert = table_checks.convert_dataset
    def malformed(graph):
        tables = convert(graph)
        tables['people'] = replace(tables['people'], values=[None])
        return tables
    monkeypatch.setattr(table_checks, 'convert_dataset', malformed)
    result = client.post('/api/datasets/sample/validations').json()
    assert not result['passed'] and 'people 二元表' in result['incomplete']
    assert any(i['code'] == 'table_unreadable' for i in result['issues'])
