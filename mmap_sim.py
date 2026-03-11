#!/usr/bin/env python3
"""Memory-Mapped File Simulator — page-faulting virtual memory over files."""
import os

class MMapSim:
    PAGE_SIZE = 4096
    def __init__(self, filename, size):
        self.filename = filename; self.size = size
        self.pages = {}; self.dirty = set()
        if not os.path.exists(filename):
            with open(filename, 'wb') as f: f.write(b'\0' * size)
    def _load_page(self, pn):
        if pn not in self.pages:
            with open(self.filename, 'rb') as f:
                f.seek(pn * self.PAGE_SIZE)
                self.pages[pn] = bytearray(f.read(self.PAGE_SIZE) or b'\0' * self.PAGE_SIZE)
    def read(self, offset, length):
        result = bytearray()
        while len(result) < length:
            pn = offset // self.PAGE_SIZE; self._load_page(pn)
            po = offset % self.PAGE_SIZE
            chunk = min(length - len(result), self.PAGE_SIZE - po)
            result.extend(self.pages[pn][po:po+chunk]); offset += chunk
        return bytes(result)
    def write(self, offset, data):
        for i, b in enumerate(data):
            pn = (offset + i) // self.PAGE_SIZE; self._load_page(pn)
            self.pages[pn][(offset + i) % self.PAGE_SIZE] = b; self.dirty.add(pn)
    def flush(self):
        with open(self.filename, 'r+b') as f:
            for pn in self.dirty: f.seek(pn * self.PAGE_SIZE); f.write(self.pages[pn])
        self.dirty.clear()
    def close(self): self.flush()

if __name__ == "__main__":
    m = MMapSim("/tmp/mmap_test.bin", 8192)
    m.write(0, b"Hello at offset 0"); m.write(4100, b"Page 2 data")
    print(f"Read @0: {m.read(0, 17)}"); print(f"Read @4100: {m.read(4100, 11)}")
    print(f"Pages loaded: {len(m.pages)}, Dirty: {len(m.dirty)}")
    m.close(); os.unlink("/tmp/mmap_test.bin")
