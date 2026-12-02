"""Check the shape, identities and cells of the six generated tables."""
from rdflib.namespace import RDF
from ..formal_contexts.tables import convert_dataset, attribute_values
from ..generation import vocabulary as v

KINDS = {'people': v.FOAF.Person, 'courses': v.AIISO.Course, 'communities': v.COMMUNITY}
TARGETS = {
    'enrollment': ('courses', v.ENROLLED_IN),
    'teaching': ('courses', v.TEACHES_COURSE),
    'membership': ('communities', v.FOAF.member),
}
ATTRIBUTES = {
    'people': [('role', RDF.type, 'person_roles'), ('interest', v.INTEREST, 'interests'),
               ('expertise', v.EXPERTISE, 'expertise')],
    'courses': [('field', v.FIELD, 'fields'), ('difficulty', v.DIFFICULTY, 'course_difficulty'),
                ('teaching_method', v.TEACHING_METHOD, 'methods')],
    'communities': [('type', v.COMMUNITY_TYPE, 'community_type'), ('theme', v.THEME, 'themes'),
                    ('activity', v.ACTIVITY, 'activities')],
}


def validate_tables(graph):
    issues, incomplete = [], []
    try:
        tables = convert_dataset(graph)
    except Exception as error:
        return ([{'severity': 'error', 'code': 'table_generation', 'message': f'無法產生二元表：{error}'}],
                ['六張二元表'])
    entities = {name: sorted(graph.subjects(RDF.type, kind), key=str)
                for name, kind in KINDS.items()}

    def add(code, message, table, **details):
        issues.append({'severity': 'error', 'code': code, 'message': message,
                       'entity': table, **details})

    for name in (*KINDS, *TARGETS):
        if name not in tables:
            add('missing_table', '缺少二元表', name)
            incomplete.append(f'{name} 二元表')
            continue
        try:
            table = tables[name]
            row_kind = name if name in KINDS else 'people'
            expected_rows = entities[row_kind]
            row_ids = [item.get('uri') for item in table.row_entities]
            rows_match = row_ids == list(map(str, expected_rows))
            if not rows_match:
                add('table_rows', '表格列的物件集合或順序不一致', name)
            if table.rows != [item.get('label') for item in table.row_entities]:
                add('table_row_labels', '表格列與物件名稱不一致', name)
            if len(table.rows) != len(row_ids) or len(table.values) != len(table.rows):
                add('table_dimensions', '表格列、物件與矩陣維度不一致', name)
            if name in TARGETS:
                target_kind, predicate = TARGETS[name]
                expected_columns = entities[target_kind]
                column_ids = [item.get('uri') for item in (table.column_entities or [])]
                columns_match = column_ids == list(map(str, expected_columns))
                if not columns_match:
                    add('table_columns', '表格欄的物件集合或順序不一致', name)
                if table.columns != [item.get('label') for item in (table.column_entities or [])]:
                    add('table_column_labels', '表格欄與物件名稱不一致', name)
                if len(table.columns) != len(column_ids):
                    add('table_column_dimensions', '表格欄與物件數量不一致', name)
                if predicate == v.FOAF.member:
                    facts = {(person, group) for group, person in graph.subject_objects(predicate)}
                else:
                    facts = set(graph.subject_objects(predicate))
            else:
                attributes = {f"{prefix}:{value.rsplit('/', 1)[-1]}": (predicate, value)
                              for prefix, predicate, field in ATTRIBUTES[name]
                              for value in attribute_values(field)}
                expected_columns = list(attributes)
                columns_match = table.columns == expected_columns
                if not columns_match:
                    add('table_columns', '形式脈絡的屬性欄不一致', name)
                facts = {(entity, label) for label, (predicate, value) in attributes.items()
                         for entity in graph.subjects(predicate, value)}
            for index, row in enumerate(table.values):
                if len(row) != len(table.columns):
                    add('table_row_dimensions', '表格列的格子數量不一致', name,
                        source=f'第 {index + 1} 列')
                check_facts = rows_match and columns_match and index < len(expected_rows)
                for column, value in enumerate(row):
                    if type(value) is not int or value not in (0, 1):
                        add('non_binary', '表格含有非二元值', name,
                            source=f'第 {index + 1} 列', target=f'第 {column + 1} 欄', value=str(value))
                    elif check_facts and column < len(expected_columns):
                        expected = int((expected_rows[index], expected_columns[column]) in facts)
                        if value != expected:
                            add('table_fact_mismatch', '表格數值與原始 RDF 事實不一致', name,
                                source=f'第 {index + 1} 列', target=f'第 {column + 1} 欄',
                                value=value, expected=expected)
        except (AttributeError, TypeError, KeyError, ValueError) as error:
            add('table_unreadable', f'表格結構無法檢查：{error}', name)
            incomplete.append(f'{name} 二元表')
    return issues, incomplete
