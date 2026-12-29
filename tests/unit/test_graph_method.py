import subprocess
import sys

from neo4jsbml import graph_method


class TestGraphMethod:
    def test_compare_labels(self):
        assert graph_method.GraphMethod.compare_labels(first="A", second="a")
        assert not graph_method.GraphMethod.compare_labels(first="A", second="b")

        assert graph_method.GraphMethod.compare_labels(first="A", second=["a"])
        assert not graph_method.GraphMethod.compare_labels(first="A", second=["b"])

        assert graph_method.GraphMethod.compare_labels(first=["A"], second="a")
        assert not graph_method.GraphMethod.compare_labels(first=["A"], second="b")

        assert graph_method.GraphMethod.compare_labels(first=["A"], second=["a"])
        assert not graph_method.GraphMethod.compare_labels(first=["A"], second=["b"])

        assert graph_method.GraphMethod.compare_labels(
            first=["Compartment"], second=["Compartment"]
        )

    def test_from_document_repeated(self):
        # Used to crash the interpreter at random: run it in another process.
        code = (
            "import libsbml\n"
            "from neo4jsbml import graph_method\n"
            "for _ in range(200):\n"
            "    doc = libsbml.SBMLDocument(3, 2)\n"
            "    gm = graph_method.GraphMethod.from_document(document=doc)\n"
            "    assert 'KineticLaw' in gm.select_labels()\n"
        )
        ret = subprocess.run([sys.executable, "-c", code], capture_output=True)
        assert ret.returncode == 0, ret.stderr
