"""
Equipment Tool Catalog Visualizer
=================================
Main Streamlit application.
"""

from collections import defaultdict
from typing import List, Dict, Any

import streamlit as st
import pandas as pd

from models import Tool, Property
from parser import parse_tool_catalog
from graph_builder import build_full_graph, get_neighborhood, get_impact_subgraph
from visualization import create_pyvis_network, render_graph


# =============================================================================
# PAGE CONFIG
# =============================================================================

def setup_page():
    """Configure Streamlit page settings."""
    st.set_page_config(
        page_title="Tool Catalog Visualizer",
        page_icon="🔧",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    st.markdown("""
    <style>
        #MainMenu, footer, header {visibility: hidden;}
        .block-container {padding-top: 1rem;}
    </style>
    """, unsafe_allow_html=True)


# =============================================================================
# SIDEBAR
# =============================================================================

def render_sidebar():
    """Render sidebar with file uploader."""
    with st.sidebar:
        st.title("🔧 Tool Catalog Visualizer")
        st.caption("Equipment hierarchy & configuration dependencies")
        st.divider()
        
        uploaded_file = st.file_uploader("Upload XML File", type=['xml'])
        
    return uploaded_file


def render_filter_sidebar(G, tool: Tool):
    """Render filter controls in sidebar."""
    with st.sidebar:
        st.divider()
        st.subheader("🔍 Filter View")
        
        # Collect node options by type
        elements = [n for n, d in G.nodes(data=True) if d.get('node_type') == 'element']
        properties = [n for n, d in G.nodes(data=True) if d.get('node_type') in ('property', 'affected')]
        options_nodes = [n for n, d in G.nodes(data=True) if d.get('node_type') == 'option']
        
        filter_type = st.radio("Filter by", ["Show All", "Equipment/Element", "Property", "Config Option"])
        
        center_node = None
        if filter_type == "Equipment/Element":
            elem_labels = {n: G.nodes[n].get('label', n) for n in elements}
            selected = st.selectbox("Select Element", [""] + elements, 
                                   format_func=lambda x: elem_labels.get(x, x) if x else "-- Select --")
            center_node = selected if selected else None
        elif filter_type == "Property":
            prop_labels = {n: f"{G.nodes[n].get('label', '')} ({G.nodes[n].get('owner', '')})" for n in properties}
            selected = st.selectbox("Select Property", [""] + properties,
                                   format_func=lambda x: prop_labels.get(x, x) if x else "-- Select --")
            center_node = selected if selected else None
        elif filter_type == "Config Option":
            opt_labels = {n: G.nodes[n].get('label', n) for n in options_nodes}
            selected = st.selectbox("Select Option", [""] + options_nodes,
                                   format_func=lambda x: opt_labels.get(x, x) if x else "-- Select --")
            center_node = selected if selected else None
        
        radius = st.slider("Neighborhood Radius", 1, 4, 2, help="How many hops from selected node")
        
        st.divider()
        st.subheader("📊 Statistics")
        st.metric("Total Nodes", len(G.nodes()))
        st.metric("Total Edges", len(G.edges()))
        impact_edges = sum(1 for _, _, d in G.edges(data=True) if d.get('edge_type') == 'impacts')
        st.metric("Config Impacts", impact_edges)
        
    return center_node, radius


# =============================================================================
# TAB: DEPENDENCY GRAPH
# =============================================================================

def render_graph_tab(G, center_node, radius):
    """Render the dependency graph tab."""
    # Apply filter
    if center_node and center_node in G:
        display_G = get_neighborhood(G, center_node, radius)
        st.caption(f"Showing {len(display_G.nodes())} nodes within {radius} hops of '{G.nodes[center_node].get('label', center_node)}'")
    else:
        if len(G.nodes()) > 100:
            st.warning(f"Graph has {len(G.nodes())} nodes. Showing only config dependencies. Use filters to explore.")
            display_G = get_impact_subgraph(G)
        else:
            display_G = G
    
    st.markdown("*Drag nodes • Scroll to zoom • Hover for details*")
    net = create_pyvis_network(display_G, "550px")
    render_graph(net, 550)
    
    # Legend below graph
    st.markdown("---")
    cols = st.columns(6)
    cols[0].markdown("🔵 **Equipment**")
    cols[1].markdown("🩵 **Element**")
    cols[2].markdown("🟢 **Property**")
    cols[3].markdown("🟠 **Option**")
    cols[4].markdown("🔴 **Affected**")
    cols[5].markdown("🔴 **Red Edge** = Impact")


# =============================================================================
# TAB: EQUIPMENT TREE
# =============================================================================

def render_equipment_tab(tool: Tool):
    """Render the equipment hierarchy tab."""
    st.markdown("### Equipment Hierarchy")
    
    for dh in tool.dh_equips:
        with st.expander(f"📦 {dh.code}" + (" ⭐" if dh.is_main_segment else ""), expanded=dh.is_main_segment):
            st.caption(f"Type: {dh.equip_type}")
            
            for elem in dh.elements:
                icon = "🔷" if elem.is_main else "▫️"
                conn = f" ({elem.connection_type})" if elem.connection_type else ""
                ref = f" → {elem.ref_equip}" if elem.ref_equip else ""
                st.markdown(f"{icon} **{elem.code}**{conn}{ref}")


# =============================================================================
# TAB: PROPERTIES
# =============================================================================

def render_properties_tab(tool: Tool):
    """Render the properties table tab."""
    st.markdown("### Properties")
    
    show_hidden = st.checkbox("Show hidden properties", value=False)
    
    props_by_owner: Dict[str, List[Property]] = defaultdict(list)
    for prop in tool.properties:
        if not show_hidden and prop.is_hidden:
            continue
        owner = prop.owner_equip if prop.owner_equip else "Tool-level"
        props_by_owner[owner].append(prop)
    
    for owner in sorted(props_by_owner.keys()):
        props = props_by_owner[owner]
        with st.expander(f"📁 {owner} ({len(props)} properties)"):
            rows = []
            for p in props:
                has_impact = "⚡" if p.has_config_impact else ""
                rows.append({
                    "Code": p.code,
                    "Display": p.display_name,
                    "Value": p.value or "-",
                    "Unit": p.unit or "-",
                    "Options": len(p.value_options),
                    "Impact": has_impact
                })
            st.dataframe(rows, use_container_width=True, hide_index=True)


# =============================================================================
# TAB: CONFIG IMPACTS
# =============================================================================

def render_impacts_tab(tool: Tool):
    """Render the configuration impacts tab."""
    st.markdown("### Configuration Impact Relationships")
    st.caption("Shows which property options affect other properties (PropertyConfig)")
    
    # Collect all impact relationships
    impact_rows = _collect_impact_rows(tool)
    
    if not impact_rows:
        st.info("No PropertyConfig impact relationships found in this catalog.")
        return
    
    # Summary metrics
    col1, col2, col3 = st.columns(3)
    col1.metric("Total Impact Relations", len(impact_rows))
    
    source_props = list(set(r["Source Property"] for r in impact_rows))
    col2.metric("Properties with Impacts", len(source_props))
    
    formulas = sum(1 for r in impact_rows if r["Formula?"])
    col3.metric("Formula-based", formulas)
    
    st.divider()
    
    # Filter by source property
    selected_source = st.selectbox("Filter by Source Property", ["All"] + sorted(source_props))
    
    filtered_rows = impact_rows
    if selected_source != "All":
        filtered_rows = [r for r in impact_rows if r["Source Property"] == selected_source]
    
    # Display table
    df = pd.DataFrame(filtered_rows)
    st.dataframe(df, use_container_width=True, hide_index=True, height=300)
    
    st.divider()
    
    # Detailed tree view
    st.markdown("### Detailed Impact View")
    _render_detailed_impacts(filtered_rows)


def _collect_impact_rows(tool: Tool) -> List[Dict[str, Any]]:
    """Collect all PropertyConfig impact relationships."""
    impact_rows = []
    
    for prop in tool.properties:
        if not prop.has_config_impact:
            continue
        
        for vo in prop.value_options:
            if not vo.has_impacts:
                continue
            
            for pc in vo.property_configs:
                value = pc.value or "-"
                
                impact_rows.append({
                    "Source Property": prop.display_name or prop.code,
                    "Source Owner": prop.owner_equip or "Tool",
                    "When Value =": vo.value,
                    "→ Affects": pc.display_name or pc.code,
                    "Affected Owner": pc.owner_equip or "Tool",
                    "Sets To": value,
                    "Formula?": "📐" if pc.is_formula else ""
                })
    
    return impact_rows


def _render_detailed_impacts(impact_rows: List[Dict[str, Any]]):
    """Render detailed tree view of impacts."""
    # Group by source property
    impacts_by_source: Dict[str, List[Dict]] = defaultdict(list)
    for row in impact_rows:
        key = f"{row['Source Property']} ({row['Source Owner']})"
        impacts_by_source[key].append(row)
    
    for source, impacts in sorted(impacts_by_source.items()):
        with st.expander(f"⚡ {source} — {len(impacts)} impacts"):
            # Group by option value
            by_option: Dict[str, List[Dict]] = defaultdict(list)
            for imp in impacts:
                by_option[imp['When Value =']].append(imp)
            
            for option_value, option_impacts in by_option.items():
                st.markdown(f"**When** = `{option_value}`:")
                
                for imp in option_impacts:
                    formula_badge = " 📐" if imp["Formula?"] else ""
                    st.markdown(f"  - → **{imp['→ Affects']}** = `{imp['Sets To']}`{formula_badge}")
                
                st.markdown("")  # spacing


# =============================================================================
# WELCOME SCREEN
# =============================================================================

def render_welcome():
    """Render welcome screen when no file uploaded."""
    st.header("Getting Started")
    
    st.info("""
    **Upload an XML Tool Catalog to visualize:**
    - Equipment hierarchy (DHEquip → Element)
    - Property ownership (Element → Property)
    - Configuration dependencies (ValueOption → PropertyConfig)
    
    **Red edges** show which options affect other properties!
    """)
    
    st.subheader("Example: Configuration Dependency")
    st.code("""
<Property Code="EP_FILE_CODE" DisplayName="File Code">
  <ValueOptions>
    <ValueOption Value="MSSA-DB">
      <PropertyConfig>
        <!-- This option SETS the Inner Diameter -->
        <Property Code="EP_INNER_DIAMETER" Value="86.36" />
      </PropertyConfig>
    </ValueOption>
  </ValueOptions>
</Property>
    """, language="xml")


# =============================================================================
# MAIN
# =============================================================================

def main():
    setup_page()
    
    uploaded_file = render_sidebar()
    
    if uploaded_file is None:
        render_welcome()
        return
    
    # Parse XML
    xml_content = uploaded_file.read()
    tool, errors = parse_tool_catalog(xml_content)
    
    if errors:
        for err in errors:
            st.error(err)
        return
    
    if not tool:
        st.warning("Could not parse tool from XML.")
        return
    
    # Build graph
    G = build_full_graph(tool)
    
    # Filter sidebar
    center_node, radius = render_filter_sidebar(G, tool)
    
    # Main content header
    st.subheader(f"📂 {tool.name}")
    if tool.description:
        st.caption(tool.description)
    
    # Tabs
    tab1, tab2, tab3, tab4 = st.tabs([
        "🌐 Dependency Graph", 
        "🌳 Equipment Tree", 
        "📋 Properties",
        "⚡ Config Impacts"
    ])
    
    with tab1:
        render_graph_tab(G, center_node, radius)
    
    with tab2:
        render_equipment_tab(tool)
    
    with tab3:
        render_properties_tab(tool)
    
    with tab4:
        render_impacts_tab(tool)


if __name__ == "__main__":
    main()
