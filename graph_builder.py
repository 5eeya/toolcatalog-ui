"""
Graph building logic for tool catalog visualization.
"""

import networkx as nx
from typing import Optional, Set

from models import Tool


# Node colors
COLORS = {
    'tool': '#6366F1',       # Indigo
    'equip': '#3B82F6',      # Blue
    'element': '#0EA5E9',    # Sky blue
    'property': '#10B981',   # Green
    'option': '#F59E0B',     # Orange/Amber
    'affected': '#EF4444',   # Red
}

EDGE_COLORS = {
    'hierarchy': '#94A3B8',
    'ownership': '#64748B', 
    'has_option': '#CBD5E1',
    'impacts': '#DC2626',  # Red for impact
}


def build_full_graph(tool: Tool) -> nx.DiGraph:
    """Build complete graph with all relationships."""
    G = nx.DiGraph()
    
    # Add Tool node
    G.add_node(
        'tool:root',
        label=tool.name,
        title=f"<b>{tool.name}</b><br>{tool.description}",
        node_type='tool',
        color=COLORS['tool'],
        size=30
    )
    
    # Add DHEquip and Element nodes
    for dh in tool.dh_equips:
        _add_dhequip_nodes(G, dh)
    
    # Add Property nodes and relationships
    for prop in tool.properties:
        _add_property_nodes(G, prop)
    
    return G


def _add_dhequip_nodes(G: nx.DiGraph, dh) -> None:
    """Add DHEquip and its Elements to graph."""
    G.add_node(
        dh.node_id,
        label=dh.code,
        title=f"<b>{dh.code}</b><br>Type: {dh.equip_type}<br>Main: {dh.is_main_segment}",
        node_type='equip',
        color=COLORS['equip'],
        size=25
    )
    G.add_edge('tool:root', dh.node_id, edge_type='hierarchy', color=EDGE_COLORS['hierarchy'])
    
    # Element nodes
    for elem in dh.elements:
        full_name = f"{dh.code}:{elem.code}"
        node_id = f"elem:{full_name}"
        
        G.add_node(
            node_id,
            label=elem.code,
            title=f"<b>{elem.code}</b><br>Connection: {elem.connection_type}<br>Image: {elem.image}",
            node_type='element',
            color=COLORS['element'],
            size=20,
            full_name=full_name
        )
        G.add_edge(dh.node_id, node_id, edge_type='hierarchy', color=EDGE_COLORS['hierarchy'])


def _add_property_nodes(G: nx.DiGraph, prop) -> None:
    """Add Property node and its ValueOption impacts."""
    prop_node_id = f"prop:{prop.node_id}"
    
    G.add_node(
        prop_node_id,
        label=prop.display_name or prop.code,
        title=f"<b>{prop.display_name}</b><br>Code: {prop.code}<br>Value: {prop.value or 'N/A'}<br>Unit: {prop.unit or 'N/A'}",
        node_type='property',
        color=COLORS['property'],
        size=15,
        code=prop.code,
        owner=prop.owner_equip,
        is_controller=prop.has_config_impact
    )
    
    # Link to owner element
    if prop.owner_equip:
        owners = [o.strip() for o in prop.owner_equip.split(',')]
        for owner in owners:
            owner_node = f"elem:{owner}"
            if owner_node in G:
                G.add_edge(owner_node, prop_node_id, edge_type='ownership', color=EDGE_COLORS['ownership'])
    
    # Add ValueOption nodes with impacts
    for vo in prop.value_options:
        if vo.has_impacts:
            _add_value_option_nodes(G, prop_node_id, prop.node_id, vo)


def _add_value_option_nodes(G: nx.DiGraph, prop_node_id: str, prop_id: str, vo) -> None:
    """Add ValueOption node and its impact edges."""
    vo_node_id = f"opt:{prop_id}:{vo.value}"
    
    G.add_node(
        vo_node_id,
        label=vo.value,
        title=f"<b>Option: {vo.value}</b><br>{vo.description}<br>Default: {vo.is_default}",
        node_type='option',
        color=COLORS['option'],
        size=12
    )
    
    # Property -> Option edge
    G.add_edge(prop_node_id, vo_node_id, edge_type='has_option', color=EDGE_COLORS['has_option'])
    
    # Option -> Affected Property edges (RED)
    for pc in vo.property_configs:
        affected_node_id = f"prop:{pc.node_id}"
        
        if affected_node_id not in G:
            G.add_node(
                affected_node_id,
                label=pc.display_name or pc.code,
                title=f"<b>{pc.display_name}</b><br>Code: {pc.code}<br>Affected Value: {pc.value}",
                node_type='affected',
                color=COLORS['affected'],
                size=15,
                code=pc.code,
                owner=pc.owner_equip
            )
        
        # Impact edge
        G.add_edge(
            vo_node_id, 
            affected_node_id, 
            edge_type='impacts',
            color=EDGE_COLORS['impacts'],
            width=2,
            title=f"Sets to: {pc.value}"
        )


def get_neighborhood(G: nx.DiGraph, center_node: str, radius: int = 2) -> nx.DiGraph:
    """Extract subgraph containing nodes within radius of center."""
    if center_node not in G:
        return G
    
    nodes: Set[str] = {center_node}
    current_layer: Set[str] = {center_node}
    
    for _ in range(radius):
        next_layer: Set[str] = set()
        for node in current_layer:
            next_layer.update(G.predecessors(node))
            next_layer.update(G.successors(node))
        nodes.update(next_layer)
        current_layer = next_layer
    
    return G.subgraph(nodes).copy()


def get_impact_subgraph(G: nx.DiGraph) -> nx.DiGraph:
    """Extract subgraph containing only nodes involved in config impacts."""
    impact_nodes: Set[str] = set()
    
    for source, target, data in G.edges(data=True):
        if data.get('edge_type') == 'impacts':
            impact_nodes.add(source)
            impact_nodes.add(target)
            # Add parent property of option
            for pred in G.predecessors(source):
                impact_nodes.add(pred)
    
    if impact_nodes:
        return G.subgraph(impact_nodes).copy()
    return G
