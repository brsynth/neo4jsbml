import copy
import json
import logging
from abc import ABCMeta
from typing import Any, Dict, List, Optional

from neo4jsbml import _version


class Entity(metaclass=ABCMeta):
    """Associate a Node from arrows to the Node object.

    Attributes
    ----------
    id: str
        The "id" attribute
    properties: Dict[str, str]
        The properties as defined by arrows.
        Key are the name of the property to search in the SBML.
        Values are unused.

    Methods
    -------
    add_property(self, label: str, value: str, overwrite: bool = True) -> None
        Add a property to the properties attribute

    has_property(self, label: str) -> bool
        Check if a node has a property

    clean_properties(self)
        Remove empty values

    id_to_neo4j(self, id: str = "$id") -> str
        Format the pattern identifying a node in a query

    properties_to_neo4j() -> Dict[str, str]
        Format properties to be passed as a query parameter

    @classmethod
    quote_identifier(name: str) -> str
        Quote a label or a relationship type to insert in query
    """

    def __init__(self, id: str, properties: Dict[str, str], *args, **kwargs) -> None:
        self.id = id
        self.properties = properties

    @classmethod
    def quote_identifier(cls, name: str) -> str:
        """Quote a label or a relationship type to insert in query.
        Neo4j does not accept them as query parameters.

        Parameters
        ----------
        name: str
            a label or a relationship type

        Return
        ------
        str
        """
        name = name.strip()
        # Neo4j decodes unicode escape sequences (\\uXXXX) before parsing the query,
        # a backslash could hide a backtick.
        if name == "" or "\\" in name:
            raise ValueError("Invalid label or relationship type: %r" % (name,))
        return "`" + name.replace("`", "``") + "`"

    def clean_properties(self):
        """Remove empty values.
        Sanitize string:
            - remove return line

        Return
        ------
        None
        """
        keys = []
        for key, value in self.properties.items():
            if value is None or value == "":
                keys.append(key)
            elif isinstance(value, str):
                self.properties[key] = value.replace("\n", "")
        for key in keys:
            del self.properties[key]

    def has_property(self, label: str) -> bool:
        """Check if a node has a property.

        Parameters
        ----------
        label: str
            a key to check

        Return
        ------
        bool
        """
        if label in self.properties.keys():
            return True
        return False

    def add_property(self, label: str, value: str, overwrite: bool = True) -> None:
        """Add a property to the properties attribute.

        Parameters
        ----------
        label: str
            a key
        value: str
            a value
        overwrite: bool (default: True)
            if the key exists, replace or not the value

        Return
        ------
        None
        """
        if (self.has_property(label=label) and overwrite) or not self.has_property(
            label=label
        ):
            self.properties[label] = value

    def id_to_neo4j(self, id: str = "$id") -> str:
        """Format the pattern identifying a node in a query.
        Only query parameters are written, never the values.

        Parameters
        ----------
        id: str (default: $id)
            The name of the query parameter holding the id

        Return
        ------
        str
        """
        if "tag" in self.properties.keys():
            return "{id: " + id + ", tag: $tag}"
        return "{id: " + id + "}"

    def properties_to_neo4j(self) -> Dict[str, str]:
        """Format properties to be passed as a query parameter

        Return
        ------
        Dict[str, str]
        """
        return {key: str(value) for key, value in self.properties.items()}
