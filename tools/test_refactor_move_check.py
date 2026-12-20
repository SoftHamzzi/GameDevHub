"""Tests for refactor_move_check.py. Run: python -m unittest tools/test_refactor_move_check.py"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import refactor_move_check as inv  # noqa: E402

BASE = r'''
#include "A.h"
// comment { with brace
int AFoo::Alpha(int x) const
{
    return x + 1;
}

void AFoo::Beta()
{
    FString S = TEXT("}{ not a brace");
    char C = '}';
    /* } */
}
'''


def defs(src, name="f.cpp"):
    return inv.extract(src, name)


def run(base, new, allow=None):
    """base/new: lists of source strings."""
    b = [d for i, s in enumerate(base) for d in defs(s, "b%d.cpp" % i)]
    n = [d for i, s in enumerate(new) for d in defs(s, "n%d.cpp" % i)]
    return inv.compare(b, n, allow)


class InventoryTests(unittest.TestCase):
    def test_pure_move_passes(self):
        one = "int AFoo::Alpha(int x) const { return x+1; }\n"
        two = "void AFoo::Beta()\n{\n  Do();\n}\n"
        rep = run([one + two], [two, "// moved\n" + one.replace(" ", "   ")])
        self.assertTrue(rep.ok(), inv.format_report(rep, 2, 2))

    def test_changed_token_fails(self):
        rep = run(["int A::F() { return 1; }"], ["int A::F() { return 2; }"])
        self.assertFalse(rep.ok())
        self.assertEqual(len(rep.changed), 1)
        self.assertIn("return 2", inv.format_report(rep, 1, 1))

    def test_duplicate_fails(self):
        s = "int A::F() { return 1; }"
        rep = run([s], [s, s])
        self.assertEqual(len(rep.duplicated), 1)
        self.assertFalse(rep.ok())

    def test_missing_fails(self):
        rep = run(["int A::F() { return 1; }\nint A::G() { return 2; }"], ["int A::F() { return 1; }"])
        self.assertEqual([d.qname for d in rep.missing], ["A::G"])
        self.assertFalse(rep.ok())

    def test_unexpected_new_fails(self):
        rep = run(["int A::F() { return 1; }"], ["int A::F() { return 1; }\nint A::H() { return 3; }"])
        self.assertEqual([d.qname for d in rep.unexpected], ["A::H"])
        self.assertFalse(rep.ok())

    def test_guard_change_fails(self):
        body = "int A::F() { return 1; }\n"
        rep = run(["#if !UE_BUILD_SHIPPING\n" + body + "#endif\n"], [body])
        self.assertEqual(len(rep.changed), 1)
        self.assertFalse(rep.ok())

    def test_guard_same_passes_and_else_tracked(self):
        a = "#if X\nint A::F() { return 1; }\n#else\nint A::F() { return 2; }\n#endif\n"
        rep = run([a], [a])
        self.assertTrue(rep.ok(), inv.format_report(rep, 2, 2))
        d = defs(a)
        self.assertEqual([x.guards for x in d], [("#if X",), ("#if X | #else ",)])

    def test_allowlist(self):
        base = "void A::Fin() { Old(); }\n"
        new = "void A::Fin() { New(); }\nbool A::Prepare(int k) { return true; }\n"
        rep = run([base], [new])
        self.assertFalse(rep.ok())
        allow = inv.Allow(changed=["A::Fin"], new=["A::Prepare"])
        rep = run([base], [new], allow)
        self.assertTrue(rep.ok(), inv.format_report(rep, 1, 2))
        self.assertEqual(rep.unused, [])
        self.assertEqual(len(rep.allowed_changed), 1)
        self.assertEqual(len(rep.allowed_new), 1)

    def test_unused_allowlist_reported(self):
        s = "void A::F() {}"
        rep = run([s], [s], inv.Allow(changed=["A::F"]))
        self.assertEqual(rep.unused, [("changed", "A::F")])
        self.assertTrue(rep.ok())
        self.assertFalse(rep.ok(strict_allow=True))

    def test_allow_new_file_glob(self):
        b = defs("void A::F() {}", "b.cpp")
        n = defs("void A::F() {}", "n.cpp") + defs("inline void Helper() {}", "FooInternal.h")
        rep = inv.compare(b, n, inv.Allow(new_files=["*Internal.h"]))
        self.assertTrue(rep.ok())

    def test_braces_in_strings_and_comments(self):
        d = defs(BASE)
        self.assertEqual([x.qname for x in d], ["AFoo::Alpha", "AFoo::Beta"])
        self.assertIn("}{ not a brace", d[1].text)
        self.assertNotIn("comment", d[0].text)

    def test_raw_string_braces(self):
        src = 'void A::F() { const char* S = R"x(} " { )x"; }\nvoid A::G() {}\n'
        self.assertEqual([x.qname for x in defs(src)], ["A::F", "A::G"])

    def test_constructor_initializer_list(self):
        src = ("AFoo::AFoo(int A, int B) : Base(A), Brace{B, 2}, Last{}\n{\n  Init();\n}\n"
               "AFoo::~AFoo() {}\n"
               "void AFoo::Run_Implementation(int V) { }\nbool AFoo::Run_Validate(int V) { return true; }\n")
        d = defs(src)
        self.assertEqual([x.qname for x in d],
                         ["AFoo::AFoo", "AFoo::~AFoo", "AFoo::Run_Implementation", "AFoo::Run_Validate"])
        self.assertIn("Init();", d[0].text)
        self.assertEqual(d[0].key, "AFoo::AFoo(int A, int B)")

    def test_lambda_in_body(self):
        src = ("void A::F()\n{\n  auto L = [&](int X) { if (X) { return 1; } return 2; };\n"
               "  Each([](){ Do(); });\n}\nvoid A::G() {}\n")
        d = defs(src)
        self.assertEqual([x.qname for x in d], ["A::F", "A::G"])
        self.assertIn("Each", d[0].text)

    def test_overloads_distinct(self):
        src = "void A::F(int X) {}\nvoid A::F(float X) {}\nvoid A::F(int X) const {}\n"
        d = defs(src)
        self.assertEqual(len({x.key for x in d}), 3)
        # moving one overload only is still caught
        rep = inv.compare(d, d[:2])
        self.assertEqual(len(rep.missing), 1)

    def test_named_namespace_and_free_function(self):
        src = ('namespace Elev\n{\n  const FRow* FindRow(int K) { return nullptr; }\n'
               '  FVector Anchor(const A& X) { return {}; }\n}\n'
               'namespace { int Hidden() { return 0; } }\n'
               'static void Free(int X) { }\n'
               'extern "C" { void CFn() {} }\n'
               'struct FS { int M() { return 0; } };\n'
               'void AFoo::After() {}\n')
        d = defs(src)
        self.assertEqual([x.qname for x in d],
                         ["Elev::FindRow", "Elev::Anchor", "(anon)::Hidden", "Free", "CFn", "AFoo::After"])

    def test_non_function_blocks_skipped(self):
        src = ("static const int Tbl[] = { 1, 2 };\nTArray<int> A::Data = { 1 };\n"
               "auto L = [](int X) { return X; };\nenum class E : uint8 { A, B };\n"
               "DEFINE_LOG_CATEGORY_STATIC(LogX, Log, All)\n"
               "IMPLEMENT_SIMPLE_AUTOMATION_TEST(FT, \"A.B\", 0)\nbool FT::RunTest(const FString& P) { return true; }\n"
               "static TAutoConsoleVariable<float> CVar(TEXT(\"x\"), 1.f, TEXT(\"d\"));\n")
        self.assertEqual([x.qname for x in defs(src)], ["FT::RunTest"])

    def test_operators(self):
        src = "bool A::operator==(const A& O) const { return true; }\nvoid A::operator()(int X) {}\n"
        self.assertEqual([x.qname for x in defs(src)], ["A::operator==", "A::operator()"])

    def test_line_endings_ignored(self):
        a = "void A::F()\r\n{\r\n  X();\r\n}\r\n"
        b = "void A::F()\n{\n  X();\n}\n"
        rep = run([a], [b])
        self.assertTrue(rep.ok())

    def test_whitespace_inside_tokens_is_a_change(self):
        rep = run(["void A::F() { Foo(a, b); }"], ["void A::F() { Foo(ab); }"])
        self.assertFalse(rep.ok())



if __name__ == "__main__":
    unittest.main()
