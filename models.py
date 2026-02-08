"""
Data models for Tool Catalog.
"""

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class PropertyConfig:
    """Property affected by a ValueOption selection."""
    owner_equip: str
    code: str
    display_name: str
    value: Optional[str] = None
    
    @property
    def node_id(self) -> str:
        return f"{self.owner_equip}:{self.code}" if self.owner_equip else self.code
    
    @property
    def is_formula(self) -> bool:
        """Check if value looks like a formula/expression."""
        if not self.value:
            return False
        return any(op in self.value for op in ['+', '-', '*', '/', '(', ')', ':'])


@dataclass
class ValueOption:
    """A selectable option that may affect other properties."""
    value: str
    description: str = ""
    is_default: bool = False
    represent_equipments: str = ""
    property_configs: List[PropertyConfig] = field(default_factory=list)
    
    @property
    def node_id(self) -> str:
        return f"opt:{self.value}"
    
    @property
    def has_impacts(self) -> bool:
        return len(self.property_configs) > 0


@dataclass
class Property:
    """A property belonging to an equipment element."""
    owner_equip: str
    code: str
    display_name: str
    value: Optional[str] = None
    unit: Optional[str] = None
    data_type: Optional[str] = None
    is_hidden: bool = False
    value_options: List[ValueOption] = field(default_factory=list)
    
    @property
    def node_id(self) -> str:
        return f"{self.owner_equip}:{self.code}" if self.owner_equip else self.code
    
    @property
    def has_config_impact(self) -> bool:
        return any(vo.has_impacts for vo in self.value_options)
    
    @property
    def impact_count(self) -> int:
        return sum(len(vo.property_configs) for vo in self.value_options)


@dataclass
class Element:
    """An equipment element (sub-component)."""
    code: str
    image: str = ""
    connection_type: str = ""
    ref_equip: str = ""
    is_main: bool = False
    
    @property
    def node_id(self) -> str:
        return f"elem:{self.code}"


@dataclass
class DHEquip:
    """A DHEquip (segment) containing elements."""
    code: str
    equip_type: str = ""
    is_main_segment: bool = False
    elements: List[Element] = field(default_factory=list)
    
    @property
    def node_id(self) -> str:
        return f"equip:{self.code}"


@dataclass
class Tool:
    """Root tool containing all equipment and properties."""
    name: str
    description: str = ""
    dh_equips: List[DHEquip] = field(default_factory=list)
    properties: List[Property] = field(default_factory=list)
    
    @property
    def all_elements(self) -> List[Element]:
        """Get all elements from all DHEquips."""
        elements = []
        for dh in self.dh_equips:
            elements.extend(dh.elements)
        return elements
    
    @property
    def properties_with_impacts(self) -> List[Property]:
        """Get properties that have PropertyConfig impacts."""
        return [p for p in self.properties if p.has_config_impact]
