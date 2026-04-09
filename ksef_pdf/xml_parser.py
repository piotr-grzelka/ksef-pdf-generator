from __future__ import annotations

from io import BytesIO
from typing import BinaryIO, TextIO
from xml.etree import ElementTree as ET

from .exceptions import UnsafeXmlError

XmlInput = str | bytes | BinaryIO | TextIO

_UNSAFE_XML_MARKERS = (b"<!DOCTYPE", b"<!ENTITY", b"<!ELEMENT")


def parse_xml(xml: XmlInput) -> ET.Element:
    xml_bytes = _coerce_xml_bytes(xml)
    _assert_safe_xml(xml_bytes)
    parser = ET.XMLParser()
    return ET.parse(BytesIO(xml_bytes), parser=parser).getroot()


def local_name(tag: str) -> str:
    if "}" in tag:
        return tag.rsplit("}", 1)[1]
    return tag


def find_child(element: ET.Element | None, name: str) -> ET.Element | None:
    if element is None:
        return None
    for child in element:
        if local_name(child.tag) == name:
            return child
    return None


def find_children(element: ET.Element | None, name: str) -> list[ET.Element]:
    if element is None:
        return []
    return [child for child in element if local_name(child.tag) == name]


def child_text(element: ET.Element | None, name: str) -> str | None:
    child = find_child(element, name)
    return text_value(child)


def text_value(element: ET.Element | None) -> str | None:
    if element is None or element.text is None:
        return None
    value = element.text.strip()
    return value or None


def _coerce_xml_bytes(xml: XmlInput) -> bytes:
    if isinstance(xml, bytes):
        return xml
    if isinstance(xml, str):
        return xml.encode("utf-8")

    data = xml.read()
    if isinstance(data, str):
        return data.encode("utf-8")
    return data


def _assert_safe_xml(xml_bytes: bytes) -> None:
    upper_bytes = xml_bytes.upper()
    for marker in _UNSAFE_XML_MARKERS:
        if marker in upper_bytes:
            raise UnsafeXmlError(
                "Unsafe XML construct detected. DTD and entity declarations are not allowed."
            )
