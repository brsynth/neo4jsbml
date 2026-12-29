import sys
import tempfile
from unittest import mock

import pytest

from neo4jsbml import __main__ as cli
from neo4jsbml._version import __app_name__
from neo4jsbml.cmd import run


class TestAnalyzingModel:
    def test_base(self, ecore_path, config_path):
        fname = ""
        with tempfile.NamedTemporaryFile() as fd:
            fname = fd.name

        args = ["python", "-m", __app_name__, "sbml-to-neo4j"]
        args += ["--input-config-ini", config_path]
        args += ["--input-arrows-json", fname]
        args += ["--input-model-sbml", ecore_path]

        ret = run(args)
        assert ret.returncode != 0

    def test_dry_run(self, ecore_path, config_path, pathway_one_path):
        args = ["python", "-m", __app_name__, "sbml-to-neo4j"]
        args += ["--input-config-ini", config_path]
        args += ["--input-arrows-json", pathway_one_path]
        args += ["--input-model-sbml", ecore_path]
        args += ["--parameter-dry-run"]

        ret = run(args, show_output=True)
        assert ret.returncode == 0


class TestDatabaseConnection:
    """Check how each sub-command selects the connection, without a database."""

    @pytest.fixture(
        params=["sbml-to-neo4j", "sbml-from-neo4j", "statistics", "clean"],
    )
    def base_args(self, request, ecore_path, pathway_one_path):
        args = [request.param]
        if request.param == "sbml-to-neo4j":
            args += ["--input-model-sbml", ecore_path]
        if request.param.startswith("sbml-"):
            args += ["--input-arrows-json", pathway_one_path]
        return args

    @staticmethod
    def run_unconnected(args):
        """Run a sub-command which stops right after the connection attempt."""
        with mock.patch.object(cli.connect, "Connect") as fake:
            for con in (fake, fake.from_config, fake.from_auradb):
                con.return_value.is_connected.return_value = False
            namespace = cli.parse_args(args)
            with pytest.raises(SystemExit) as exc:
                namespace.func(namespace)
        assert exc.value.code == 1
        return fake

    def test_individual_parameters(self, base_args):
        fake = self.run_unconnected(base_args + ["--input-url-str", "example"])
        fake.assert_called_once()
        assert fake.call_args[1]["url"] == "example"
        fake.from_auradb.assert_not_called()

    def test_auradb(self, base_args, auradb_path):
        fake = self.run_unconnected(base_args + ["--input-auradb-txt", auradb_path])
        fake.from_auradb.assert_called_once_with(path=auradb_path)
        fake.assert_not_called()
