#!/usr/bin/env python3
"""Patch the Alpha 1.1.2_01 main-menu bytecode and package the Jar Mod ZIP."""
import struct
import sys
import zipfile
from pathlib import Path

MENU_ENTRY = "cx.class"
HOOK_ENTRY = "AlphaQuitButtonHooks.class"
MOD_ENTRY = "mod_XLuke44sAlphaQuitButton.class"


def u1(data, pos):
    return data[pos]


def u2(data, pos):
    return struct.unpack_from(">H", data, pos)[0]


def u4(data, pos):
    return struct.unpack_from(">I", data, pos)[0]


def p2(value):
    return struct.pack(">H", value)


def p4(value):
    return struct.pack(">I", value)


def instruction_length(code, pc):
    op = code[pc]
    if op in (0x10, 0x12, 0x15, 0x16, 0x17, 0x18, 0x19,
              0x36, 0x37, 0x38, 0x39, 0x3A, 0xA9, 0xBC):
        return 2
    if op in (0x11, 0x13, 0x14, 0x84,
              0x99, 0x9A, 0x9B, 0x9C, 0x9D, 0x9E,
              0x9F, 0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5, 0xA6,
              0xA7, 0xA8, 0xC6, 0xC7,
              0xB2, 0xB3, 0xB4, 0xB5, 0xB6, 0xB7, 0xB8,
              0xBB, 0xBD, 0xC0, 0xC1):
        return 3
    if op in (0xB9, 0xBA, 0xC8, 0xC9):
        return 5
    if op == 0xC5:
        return 4
    if op == 0xAA:
        pad = (4 - ((pc + 1) & 3)) & 3
        base = pc + 1 + pad
        if base + 12 > len(code):
            raise ValueError("Truncated tableswitch")
        low, high = struct.unpack_from(">ii", code, base + 4)
        count = high - low + 1
        if count < 0:
            raise ValueError("Invalid tableswitch")
        return 1 + pad + 12 + count * 4
    if op == 0xAB:
        pad = (4 - ((pc + 1) & 3)) & 3
        base = pc + 1 + pad
        if base + 8 > len(code):
            raise ValueError("Truncated lookupswitch")
        count = struct.unpack_from(">i", code, base + 4)[0]
        if count < 0:
            raise ValueError("Invalid lookupswitch")
        return 1 + pad + 8 + count * 8
    if op == 0xC4:
        if pc + 1 >= len(code):
            raise ValueError("Truncated wide instruction")
        return 6 if code[pc + 1] == 0x84 else 4
    if op <= 0xC9:
        return 1
    raise ValueError("Unknown opcode 0x%02x at %d" % (op, pc))


def scan_code(code):
    instructions = []
    pc = 0
    while pc < len(code):
        size = instruction_length(code, pc)
        if size <= 0 or pc + size > len(code):
            raise ValueError("Invalid bytecode instruction at %d" % pc)
        instructions.append((pc, code[pc], size))
        pc += size
    if pc != len(code):
        raise ValueError("Bytecode scan did not end at method boundary")
    return instructions


class ClassFile:
    def __init__(self, raw):
        self.data = bytearray(raw)
        if self.data[:4] != b"\xca\xfe\xba\xbe":
            raise ValueError("Not a Java class file")
        self.cp_count = u2(self.data, 8)
        self.cp, self.cp_end = self._read_constant_pool(self.data, self.cp_count)
        self.extra = bytearray()

    @staticmethod
    def _read_constant_pool(data, count):
        cp = [None] * count
        pos = 10
        index = 1
        while index < count:
            tag = u1(data, pos)
            start = pos
            pos += 1
            if tag == 1:
                size = u2(data, pos)
                value = bytes(data[pos + 2:pos + 2 + size]).decode("utf-8", "replace")
                pos += size + 2
                cp[index] = (tag, value, start, pos)
            elif tag in (3, 4):
                pos += 4
                cp[index] = (tag, None, start, pos)
            elif tag in (5, 6):
                pos += 8
                cp[index] = (tag, None, start, pos)
                index += 1
            elif tag in (7, 8, 16, 19, 20):
                value = u2(data, pos)
                pos += 2
                cp[index] = (tag, value, start, pos)
            elif tag in (9, 10, 11, 12, 17, 18):
                first, second = u2(data, pos), u2(data, pos + 2)
                pos += 4
                cp[index] = (tag, first, second, start, pos)
            elif tag == 15:
                kind, ref = u1(data, pos), u2(data, pos + 1)
                pos += 3
                cp[index] = (tag, kind, ref, start, pos)
            else:
                raise ValueError("Unsupported constant-pool tag %d" % tag)
            if pos > len(data):
                raise ValueError("Truncated constant pool")
            index += 1
        return cp, pos

    def utf8(self, index):
        entry = self.cp[index]
        if not entry or entry[0] != 1:
            raise ValueError("Constant-pool entry %d is not UTF8" % index)
        return entry[1]

    def class_name(self, index):
        entry = self.cp[index]
        if not entry or entry[0] != 7:
            raise ValueError("Constant-pool entry %d is not a class" % index)
        return self.utf8(entry[1])

    def member_ref(self, index):
        entry = self.cp[index]
        if not entry or entry[0] not in (9, 10, 11):
            return None
        owner = self.class_name(entry[1])
        name_type = self.cp[entry[2]]
        if not name_type or name_type[0] != 12:
            raise ValueError("Invalid NameAndType entry")
        return owner, self.utf8(name_type[1]), self.utf8(name_type[2]), entry[0]

    def _add_utf8(self, value):
        for index, entry in enumerate(self.cp):
            if entry and entry[0] == 1 and entry[1] == value:
                return index
        raw = value.encode("utf-8")
        self.extra.extend(b"\x01" + p2(len(raw)) + raw)
        index = self.cp_count
        self.cp.append((1, value, None, None))
        self.cp_count += 1
        return index

    def _add_class(self, name):
        for index, entry in enumerate(self.cp):
            if entry and entry[0] == 7 and self.utf8(entry[1]) == name:
                return index
        name_index = self._add_utf8(name)
        self.extra.extend(b"\x07" + p2(name_index))
        index = self.cp_count
        self.cp.append((7, name_index, None, None))
        self.cp_count += 1
        return index

    def add_method_ref(self, owner, name, descriptor):
        for index, entry in enumerate(self.cp):
            if entry and entry[0] == 10:
                if self.member_ref(index) == (owner, name, descriptor, 10):
                    return index
        owner_index = self._add_class(owner)
        name_index = self._add_utf8(name)
        descriptor_index = self._add_utf8(descriptor)
        self.extra.extend(b"\x0c" + p2(name_index) + p2(descriptor_index))
        name_type_index = self.cp_count
        self.cp.append((12, name_index, descriptor_index, None, None))
        self.cp_count += 1
        self.extra.extend(b"\x0a" + p2(owner_index) + p2(name_type_index))
        method_index = self.cp_count
        self.cp.append((10, owner_index, name_type_index, None, None))
        self.cp_count += 1
        return method_index

    def with_added_pool(self):
        if not self.extra:
            return bytes(self.data)
        result = bytearray(self.data[:self.cp_end] + self.extra + self.data[self.cp_end:])
        struct.pack_into(">H", result, 8, self.cp_count)
        return bytes(result)


def skip_attributes(data, pos, count):
    for _ in range(count):
        length = u4(data, pos + 2)
        pos += 6 + length
        if pos > len(data):
            raise ValueError("Truncated class attribute")
    return pos


def methods_in_class(raw):
    cf = ClassFile(raw)
    data = cf.data
    pos = cf.cp_end + 6
    interface_count = u2(data, pos)
    pos += 2 + interface_count * 2
    field_count = u2(data, pos)
    pos += 2
    for _ in range(field_count):
        pos += 6
        attr_count = u2(data, pos)
        pos += 2
        pos = skip_attributes(data, pos, attr_count)

    method_count = u2(data, pos)
    pos += 2
    methods = []
    for _ in range(method_count):
        name = cf.utf8(u2(data, pos + 2))
        descriptor = cf.utf8(u2(data, pos + 4))
        attr_count = u2(data, pos + 6)
        pos += 8
        for _ in range(attr_count):
            attr_name = cf.utf8(u2(data, pos))
            attr_length = u4(data, pos + 2)
            attr_start = pos + 6
            if attr_name == "Code":
                code_length = u4(data, attr_start + 4)
                code_start = attr_start + 8
                methods.append({
                    "name": name,
                    "descriptor": descriptor,
                    "code_start": code_start,
                    "code_length": code_length,
                    "code_length_pos": attr_start + 4,
                    "max_stack_pos": attr_start,
                    "attribute_length_pos": pos + 2,
                    "attribute_length": attr_length,
                })
            pos = attr_start + attr_length
    return cf, methods


def patch_method_before_return(raw, method_name, descriptor, hook_name,
                               hook_descriptor, arguments):
    cf, methods = methods_in_class(raw)
    matches = [m for m in methods if m["name"] == method_name and m["descriptor"] == descriptor]
    if len(matches) != 1:
        raise ValueError("Expected one %s%s method; found %d" % (method_name, descriptor, len(matches)))

    method = matches[0]
    code = raw[method["code_start"]:method["code_start"] + method["code_length"]]
    instructions = scan_code(code)
    returns = [pc for pc, op, _size in instructions if op == 0xB1]
    if len(returns) != 1 or returns[0] != len(code) - 1:
        raise ValueError("Expected one final RETURN in %s%s" % (method_name, descriptor))

    hook_ref = cf.add_method_ref("AlphaQuitButtonHooks", hook_name, hook_descriptor)
    with_pool = cf.with_added_pool()
    _updated_cf, updated_methods = methods_in_class(with_pool)
    updated = next(m for m in updated_methods if m["name"] == method_name and m["descriptor"] == descriptor)

    if arguments == 1:
        hook_code = bytes((0x2A, 0xB8)) + p2(hook_ref)
        required_stack = 1
    elif arguments == 2:
        hook_code = bytes((0x2A, 0x2B, 0xB8)) + p2(hook_ref)
        required_stack = 2
    else:
        raise ValueError("Unsupported hook argument count")

    insertion = updated["code_start"] + updated["code_length"] - 1
    result = bytearray(with_pool)
    result[insertion:insertion] = hook_code
    struct.pack_into(">I", result, updated["code_length_pos"], updated["code_length"] + len(hook_code))
    struct.pack_into(">I", result, updated["attribute_length_pos"], updated["attribute_length"] + len(hook_code))
    old_stack = u2(result, updated["max_stack_pos"])
    struct.pack_into(">H", result, updated["max_stack_pos"], max(old_stack, required_stack))
    return bytes(result)


def patch_main_menu(raw):
    cf = ClassFile(raw)
    class_name_index = u2(cf.data, cf.cp_end + 2)
    if cf.class_name(class_name_index) != "cx":
        raise ValueError("Expected cx.class main-menu class")
    if u2(cf.data, 6) != 49:
        raise ValueError("Unexpected cx.class bytecode version; expected Alpha 1.1.2_01 class version 49")

    patched = patch_method_before_return(
        raw,
        "a",
        "()V",
        "initializeMainMenu",
        "(Lcx;)V",
        1,
    )
    patched = patch_method_before_return(
        patched,
        "a",
        "(Lfk;)V",
        "handleMainMenuButton",
        "(Lcx;Lfk;)V",
        2,
    )
    return patched


def set_java6_version(raw):
    data = bytearray(raw)
    struct.pack_into(">H", data, 6, 50)
    return bytes(data)


def build(client_jar, hooks_file, mod_file, output_zip):
    with zipfile.ZipFile(client_jar, "r") as client:
        patched_menu = patch_main_menu(client.read(MENU_ENTRY))

    hooks = set_java6_version(Path(hooks_file).read_bytes())
    mod = set_java6_version(Path(mod_file).read_bytes())
    entries = {
        MOD_ENTRY: mod,
        HOOK_ENTRY: hooks,
        MENU_ENTRY: patched_menu,
        "LICENSE.txt": Path("LICENSE.txt").read_bytes(),
    }

    output = Path(output_zip)
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, data in entries.items():
            archive.writestr(name, data)


def main():
    if len(sys.argv) != 5:
        raise SystemExit("Usage: build_mod.py CLIENT_JAR HOOKS_CLASS MOD_CLASS OUTPUT_ZIP")
    build(*sys.argv[1:])


if __name__ == "__main__":
    main()
