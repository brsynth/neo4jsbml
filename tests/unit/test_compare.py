import pytest

from conftest import compare_xml

XML = "<sbml><listOfSpecies>%s</listOfSpecies><math><minus/>%s</math></sbml>"
SPECIES = '<species id="A"/>\n<species id="B"/>'
MATH = "<ci>a</ci><ci>b</ci>"


@pytest.mark.parametrize(
    "species,math,expect",
    [
        (SPECIES, MATH, True),
        ('<species id="B"/><species id="A"/>', MATH, True),
        ('<species id="A"/><species id="C"/>', MATH, False),
        ('<species id="A"/>', MATH, False),
        (SPECIES, "<ci>b</ci><ci>a</ci>", False),
    ],
)
def test_compare_xml(tmp_path, species, math, expect):
    first, second = tmp_path / "first.xml", tmp_path / "second.xml"
    first.write_text(XML % (SPECIES, MATH))
    second.write_text(XML % (species, math))
    assert compare_xml(result=str(first), expect=str(second)) is expect
