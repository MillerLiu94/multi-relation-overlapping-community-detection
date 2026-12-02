"""Child process: calculate one complete set from a fixed dataset snapshot."""
import json
import os
import threading
import time
import sys
from pathlib import Path
from rdflib import Graph
from ..formal_contexts.tables import convert_dataset
from .service import build


def watch_parent(parent):
    if os.name == 'nt':
        import ctypes
        kernel = ctypes.windll.kernel32
        kernel.OpenProcess.restype = ctypes.c_void_p
        kernel.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
        handle = kernel.OpenProcess(0x00100000, False, parent)
        if handle:
            kernel.WaitForSingleObject(handle, 0xFFFFFFFF)
            os._exit(1)
        os._exit(1)
    else:
        while os.getppid() == parent:
            time.sleep(.2)
        os._exit(1)


def main(snapshot, output, stage, parent):
    parent = int(parent)
    # On Windows a venv launcher can sit between the server and this process.
    # watch_parent uses the actual server PID and a process handle instead.
    if os.name != 'nt' and os.getppid() != parent:
        raise RuntimeError('後端程序已結束，無法開始計算。')
    threading.Thread(target=watch_parent, args=(parent,), daemon=True).start()
    tables = convert_dataset(Graph().parse(snapshot, format='turtle'))
    lattices = {}
    for name in ('people', 'courses', 'communities'):
        Path(stage).write_text(name, encoding='utf-8')
        lattices[name] = build(tables[name])
    Path(output).write_text(json.dumps(lattices, ensure_ascii=False), encoding='utf-8')


if __name__ == '__main__':
    main(*sys.argv[1:])
