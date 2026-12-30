"""Values coming from a SBML file, Arrows or Neo4j must never be interpreted."""

from unittest import mock

import libsbml
import pytest

from conftest import is_connected
from neo4jsbml import connect, entity, sbml, snode, srelationship

CYPHERS = [
    'a"}) DETACH DELETE n //',
    'a\\"}) DETACH DELETE n //',
    "a'}) DETACH DELETE n //",
    "a\\u0022}) DETACH DELETE n //",
]
PYTHONS = [
    'x" + str(1 / 0) + "',
    'x\\" + str(1 / 0) + "',
    'say "hello"',
    "back\\slash",
]


@pytest.fixture
def fake_connect():
    """A Connect object, not registered as a singleton, with a fake driver"""
    con = connect.Connect.__new__(connect.Connect)
    con.driver = mock.MagicMock()
    con.database = "neo4j"
    return con


def get_call(con):
    session = con.driver.session.return_value.__enter__.return_value
    session.run.assert_called_once()
    args, kwargs = session.run.call_args
    return args[0], kwargs


class TestPython:
    @pytest.fixture
    def species(self):
        self.document = libsbml.SBMLDocument(3, 2)
        return self.document.createModel().createSpecies()

    @pytest.mark.parametrize("value", PYTHONS)
    def test_node_properties(self, species, value):
        obj = sbml.SbmlFromNeo4j.__new__(sbml.SbmlFromNeo4j)
        obj.add_node_properties(
            current=species, data={"node": {"name": value}}, props={"name": "str"}
        )
        assert species.getName() == value

    @pytest.mark.parametrize("value", PYTHONS)
    def test_neighbor_properties(self, species, value):
        obj = sbml.SbmlFromNeo4j.__new__(sbml.SbmlFromNeo4j)
        obj.connection = mock.Mock()
        obj.connection.query_neighbor.return_value = [
            {"nodeLabels": ["Name"], "nodeNeighbor": {"id": value}}
        ]
        obj.add_neighbor_properties(
            current=species, data={"nodeId": "1"}, props={"id": "str"}, successors=[]
        )
        assert species.getName() == value

    def test_cast_properties(self, species):
        obj = sbml.SbmlFromNeo4j.__new__(sbml.SbmlFromNeo4j)
        data = {"initialAmount": "1.5", "boundaryCondition": "True", "charge": "nan"}
        obj.add_node_properties(
            current=species, data={"node": data}, props=dict.fromkeys(data, "str")
        )
        assert species.getInitialAmount() == 1.5
        assert species.getBoundaryCondition() is True


class TestCypher:
    @pytest.mark.parametrize("value", CYPHERS)
    def test_nodes(self, fake_connect, value):
        nod = snode.SNode(
            id=value, labels=["Species"], properties={"name": value, "tag": value}
        )
        nod.clean_properties()
        fake_connect.create_nodes(nodes=[nod])
        query, params = get_call(fake_connect)
        assert "DELETE" not in query
        assert params["id"] == params["tag"] == value
        assert params["properties"] == {"name": value, "tag": value}

    @pytest.mark.parametrize("value", CYPHERS)
    def test_relationships(self, fake_connect, value):
        rel = srelationship.SRelationship(
            id="",
            from_label="Species",
            to_label="Compartment",
            from_id=value,
            to_id=value,
            label="IN",
            properties={"tag": value},
        )
        fake_connect.create_relationships(relationships=[rel])
        query, params = get_call(fake_connect)
        assert "DELETE" not in query
        assert params["from_id"] == params["to_id"] == params["tag"] == value

    def test_quote_identifier(self):
        quote = entity.Entity.quote_identifier
        assert quote("Species") == "`Species`"
        assert quote("a`) DETACH DELETE n //") == "`a``) DETACH DELETE n //`"
        for name in ["", " ", "a\\u0060) DETACH DELETE n //"]:
            with pytest.raises(ValueError):
                quote(name)

    @is_connected
    @pytest.mark.parametrize("value", CYPHERS)
    def test_database(self, init_driver, value):
        label = "Injection`Test"
        nodes = [
            snode.SNode(id=x, labels=[label], properties={"name": value})
            for x in ["witness", value]
        ]
        rel = srelationship.SRelationship(
            id="",
            from_label=label,
            to_label=label,
            from_id="witness",
            to_id=value,
            label="HAS`TEST",
            properties={},
        )
        try:
            init_driver.create_nodes(nodes=nodes)
            init_driver.create_relationships(relationships=[rel])
            res = init_driver.query_node(label=label)
            assert {x["node"]["id"] for x in res} == {"witness", value}
            assert {x["node"]["name"] for x in res} == {value}
            assert len(init_driver.query_neighbor(elementId=res[0]["nodeId"])) == 1
        finally:
            init_driver.query("MATCH (n:`Injection``Test`) DETACH DELETE n")
