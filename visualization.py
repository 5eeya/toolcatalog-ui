"""
PyVis visualization for tool catalog graphs.
"""

import tempfile
import networkx as nx
from pyvis.network import Network
import streamlit.components.v1 as components


PYVIS_OPTIONS = """
{
    "physics": {
        "enabled": true,
        "solver": "forceAtlas2Based",
        "forceAtlas2Based": {
            "gravitationalConstant": -50,
            "centralGravity": 0.01,
            "springLength": 150,
            "springConstant": 0.08,
            "avoidOverlap": 0.5
        },
        "stabilization": {"iterations": 200}
    },
    "nodes": {
        "font": {"size": 11, "face": "system-ui"},
        "borderWidth": 2,
        "shadow": true
    },
    "edges": {
        "arrows": {"to": {"enabled": true, "scaleFactor": 0.5}},
        "smooth": {"type": "cubicBezier", "roundness": 0.4},
        "width": 1.5
    },
    "interaction": {
        "hover": true,
        "tooltipDelay": 100,
        "dragNodes": true,
        "zoomView": true
    }
}
"""


def create_pyvis_network(G: nx.DiGraph, height: str = "600px") -> Network:
    """Create PyVis network from NetworkX graph."""
    net = Network(
        height=height,
        width="100%",
        directed=True,
        notebook=False,
        bgcolor='#FFFFFF',
        font_color='#1F2937'
    )
    
    net.set_options(PYVIS_OPTIONS)
    
    # Add nodes
    for node, data in G.nodes(data=True):
        net.add_node(
            node,
            label=data.get('label', node),
            title=data.get('title', node),
            color=data.get('color', '#6B7280'),
            size=data.get('size', 15),
            shape='dot'
        )
    
    # Add edges
    for source, target, data in G.edges(data=True):
        net.add_edge(
            source,
            target,
            color=data.get('color', '#94A3B8'),
            width=data.get('width', 1.5),
            title=data.get('title', '')
        )
    
    return net


def render_graph(net: Network, height: int = 600) -> None:
    """Render PyVis network in Streamlit."""
    with tempfile.NamedTemporaryFile(delete=False, suffix='.html', mode='w', encoding='utf-8') as f:
        net.save_graph(f.name)
        temp_path = f.name
    
    with open(temp_path, 'r', encoding='utf-8') as f:
        html = f.read()
    
    # Inject clean styling
    css = "<style>body{margin:0;background:#fff}#mynetwork{border:1px solid #e2e8f0;border-radius:8px}</style>"
    html = html.replace('</head>', f'{css}</head>')
    
    components.html(html, height=height + 30, scrolling=False)
