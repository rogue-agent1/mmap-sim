#!/usr/bin/env python3
"""mmap_sim - Memory-mapped file I/O simulator with page management."""
import sys, math

class Page:
    def __init__(self, offset, size):
        self.offset = offset
        self.size = size
        self.data = bytearray(size)
        self.dirty = False

class MMapFile:
    def __init__(self, data=b"", page_size=64):
        self.page_size = page_size
        self.file_data = bytearray(data)
        self.pages = {}
        self.access_order = []

    def _load_page(self, page_num):
        if page_num not in self.pages:
            offset = page_num * self.page_size
            page = Page(offset, self.page_size)
            end = min(offset + self.page_size, len(self.file_data))
            if offset < len(self.file_data):
                page.data[:end - offset] = self.file_data[offset:end]
            self.pages[page_num] = page
        if page_num in self.access_order:
            self.access_order.remove(page_num)
        self.access_order.append(page_num)
        return self.pages[page_num]

    def read(self, offset, length):
        result = bytearray()
        while length > 0:
            pn = offset // self.page_size
            po = offset % self.page_size
            page = self._load_page(pn)
            chunk = min(length, self.page_size - po)
            result.extend(page.data[po:po + chunk])
            offset += chunk
            length -= chunk
        return bytes(result)

    def write(self, offset, data):
        i = 0
        while i < len(data):
            pn = (offset + i) // self.page_size
            po = (offset + i) % self.page_size
            page = self._load_page(pn)
            chunk = min(len(data) - i, self.page_size - po)
            page.data[po:po + chunk] = data[i:i + chunk]
            page.dirty = True
            i += chunk
        needed = offset + len(data)
        if needed > len(self.file_data):
            self.file_data.extend(b"\x00" * (needed - len(self.file_data)))

    def flush(self):
        flushed = 0
        for pn, page in self.pages.items():
            if page.dirty:
                offset = page.offset
                end = min(offset + self.page_size, len(self.file_data))
                self.file_data[offset:end] = page.data[:end - offset]
                page.dirty = False
                flushed += 1
        return flushed

    def evict_lru(self):
        for pn in list(self.access_order):
            page = self.pages[pn]
            if page.dirty:
                self.file_data[page.offset:page.offset + page.size] = page.data
            del self.pages[pn]
            self.access_order.remove(pn)
            return pn
        return None

def test():
    m = MMapFile(b"Hello, World! This is a test of mmap simulation.", page_size=16)
    assert m.read(0, 5) == b"Hello"
    assert m.read(7, 5) == b"World"
    m.write(0, b"HELLO")
    assert m.read(0, 5) == b"HELLO"
    assert m.pages[0].dirty
    flushed = m.flush()
    assert flushed >= 1
    assert m.file_data[:5] == bytearray(b"HELLO")
    m.write(100, b"extended")
    assert len(m.file_data) >= 108
    assert m.read(100, 8) == b"extended"
    evicted = m.evict_lru()
    assert evicted is not None
    assert len(m.pages) < len(m.access_order) + 1
    print("All tests passed!")

if __name__ == "__main__":
    test() if "--test" in sys.argv else print("mmap_sim: Memory-mapped file simulator. Use --test")
