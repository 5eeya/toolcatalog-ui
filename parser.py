"""
XML parsing with namespace handling.
"""

from typing import Tuple, List, Optional, Generator, Any
from lxml import etree

from models import Tool, DHEquip, Element, Property, ValueOption, PropertyConfig


def strip_namespace(tag: str) -> str:
    """Remove namespace prefix from tag."""
    if '}' in tag:
        return tag.split('}', 1)[1]
    return tag


def find_all(elem: Any, path: str) -> List[Any]:
    """Find all descendant elements matching local name."""
    return elem.xpath(f".//*[local-name()='{path}']")


def find_direct(elem: Any, path: str) -> Generator[Any, None, None]:
    """Find direct children matching local name."""
    for child in elem:
        if strip_namespace(child.tag) == path:
            yield child


def parse_property_config(pc_prop: Any) -> PropertyConfig:
    """Parse a PropertyConfig Property element."""
    return PropertyConfig(
        owner_equip=pc_prop.get('OwnerEquip', ''),
        code=pc_prop.get('Code', ''),
        display_name=pc_prop.get('DisplayName', ''),
        value=pc_prop.get('Value')
    )


def parse_value_option(vo_elem: Any) -> ValueOption:
    """Parse a ValueOption element including its PropertyConfigs."""
    vo = ValueOption(
        value=vo_elem.get('Value', ''),
        description=vo_elem.get('Description', ''),
        is_default=vo_elem.get('IsDefault', 'false').lower() == 'true',
        represent_equipments=vo_elem.get('RepresentEquipments', '')
    )
    
    # Parse PropertyConfig - THE KEY DEPENDENCY LOGIC
    for pc_container in find_direct(vo_elem, 'PropertyConfig'):
        for pc_prop in find_direct(pc_container, 'Property'):
            vo.property_configs.append(parse_property_config(pc_prop))
    
    return vo


def parse_property(prop_elem: Any) -> Property:
    """Parse a Property element."""
    prop = Property(
        owner_equip=prop_elem.get('OwnerEquip', ''),
        code=prop_elem.get('Code', ''),
        display_name=prop_elem.get('DisplayName', ''),
        value=prop_elem.get('Value'),
        unit=prop_elem.get('Unit'),
        data_type=prop_elem.get('DataType'),
        is_hidden=prop_elem.get('IsHidden', 'false').lower() == 'true'
    )
    
    # Parse ValueOptions
    for vo_container in find_direct(prop_elem, 'ValueOptions'):
        for vo_elem in find_direct(vo_container, 'ValueOption'):
            prop.value_options.append(parse_value_option(vo_elem))
    
    return prop


def parse_element(elem: Any) -> Element:
    """Parse an Element."""
    return Element(
        code=elem.get('DefaultCode', ''),
        image=elem.get('Image', ''),
        connection_type=elem.get('ConnectionType', ''),
        ref_equip=elem.get('RefEquip', ''),
        is_main=elem.get('IsMainElement', 'false').lower() == 'true'
    )


def parse_dhequip(dh_elem: Any) -> DHEquip:
    """Parse a DHEquip element."""
    dh_equip = DHEquip(
        code=dh_elem.get('DefaultCode', ''),
        equip_type=dh_elem.get('DHEquipType', ''),
        is_main_segment=dh_elem.get('IsMainSegment', 'false').lower() == 'true'
    )
    
    # Parse child Elements
    for elem in dh_elem:
        if strip_namespace(elem.tag) == 'Element':
            dh_equip.elements.append(parse_element(elem))
    
    return dh_equip


def parse_tool_catalog(xml_content: bytes) -> Tuple[Optional[Tool], List[str]]:
    """
    Parse XML Tool Catalog handling namespaces.
    
    Returns:
        Tuple of (Tool object, list of error messages)
    """
    errors: List[str] = []
    
    try:
        root = etree.fromstring(xml_content)
    except etree.XMLSyntaxError as e:
        errors.append(f"XML Syntax Error: {str(e)}")
        return None, errors
    
    # Create Tool
    tool = Tool(
        name=root.get('DisplayName', root.get('name', 'Unknown Tool')),
        description=root.get('Description', '')
    )
    
    # Parse SubEquips -> DHEquip -> Element
    for sub_equips in find_all(root, 'SubEquips'):
        for dh_elem in find_direct(sub_equips, 'DHEquip'):
            tool.dh_equips.append(parse_dhequip(dh_elem))
    
    # Parse Properties (skip those inside PropertyConfig)
    for prop_elem in find_all(root, 'Property'):
        parent = prop_elem.getparent()
        if parent is not None and strip_namespace(parent.tag) == 'PropertyConfig':
            continue
        tool.properties.append(parse_property(prop_elem))
    
    return tool, errors
