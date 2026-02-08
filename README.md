# Tool Catalog Visualizer 🔧

A Streamlit-based web application for visualizing **Equipment Tool Catalog** XML files. This utility parses complex XML configurations used in industrial drilling tools and displays the relationships between equipment, elements, properties, and configuration dependencies in an interactive graph.

## What It Does

This visualizer helps engineers and developers understand the complex dependency relationships in Tool Catalog XML files:

- **Equipment Hierarchy**: Shows how DHEquip (segments) contain Elements (sub-components)
- **Property Ownership**: Maps which properties belong to which equipment/elements
- **Configuration Dependencies**: Visualizes how selecting certain property values (ValueOptions) can automatically set other properties (PropertyConfig)

### The Problem It Solves

Tool Catalog XML files can contain hundreds of properties with hidden configuration dependencies. When a user selects a "File Code" option (like `MSSA-DB`), it may automatically set other properties (like `Inner Diameter = 86.36mm`). These relationships are buried in nested XML and hard to trace manually.

**This tool makes those hidden dependencies visible.**

## Features

| Feature | Description |
|---------|-------------|
| 🌐 **Interactive Graph** | Drag, zoom, and explore nodes with PyVis network visualization |
| 🔴 **Red Impact Edges** | Clearly shows which options affect other properties |
| 🔍 **Filtering** | Focus on specific equipment, properties, or config options |
| 🌳 **Equipment Tree** | Hierarchical view of DHEquip → Element structure |
| 📋 **Properties Table** | Browse all properties grouped by owner |
| ⚡ **Config Impacts** | Detailed table of all PropertyConfig relationships |
| 📐 **Formula Detection** | Identifies calculated values vs static values |

## Installation

### Prerequisites
- Python 3.9+

### Setup

```bash
# Clone or navigate to project directory
cd toolcatalog-ui

# Install dependencies
pip install -r requirements.txt

# Run the application
streamlit run app.py
```

The app will open at `http://localhost:8501`

## Usage

1. **Upload XML**: Click "Upload XML File" in the sidebar and select a Tool Catalog XML file
2. **Explore Graph**: The Dependency Graph tab shows all relationships
   - 🔵 Blue = Equipment (DHEquip)
   - 🩵 Cyan = Element (sub-component)
   - 🟢 Green = Property
   - 🟠 Orange = ValueOption choice
   - 🔴 Red = Affected property (impacted by config)
   - **Red edges** = Configuration impact relationships
3. **Filter**: Use sidebar to focus on specific nodes
4. **Browse**: Check Equipment Tree, Properties, and Config Impacts tabs

## Project Structure

```
toolcatalog-ui/
├── app.py              # Main Streamlit application
├── models.py           # Data classes (Tool, Property, ValueOption, etc.)
├── parser.py           # XML parsing with namespace handling
├── graph_builder.py    # NetworkX graph construction
├── visualization.py    # PyVis network rendering
├── requirements.txt    # Python dependencies
├── lib/                # Frontend JS/CSS libraries (PyVis, vis-network)
└── sample_*.xml        # Sample XML files for testing
```

## Sample Files

| File | Description |
|------|-------------|
| `sample_telescope.xml` | TeleScope 675 IWOB - Complex tool with many PropertyConfig relationships |
| `sample_equipment.xml` | PPDT-B Pipe Detection Tool - Simpler equipment hierarchy |
| `sample_catalog.xml` | Basic formula-based dependency example |

## Understanding PropertyConfig

The key feature this tool visualizes is **PropertyConfig** - a pattern where selecting a ValueOption automatically sets other properties:

```xml
<Property Code="EP_FILE_CODE" DisplayName="File Code">
  <ValueOptions>
    <ValueOption Value="MSSA-DB" Description="Inconel, 4 1/2 IF Pin">
      <PropertyConfig>
        <!-- When EP_FILE_CODE = "MSSA-DB", set Inner Diameter -->
        <Property Code="EP_INNER_DIAMETER" Value="86.36" />
      </PropertyConfig>
    </ValueOption>
  </ValueOptions>
</Property>
```

In the graph, this appears as:
```
[Property: File Code] → [Option: MSSA-DB] ═══▶ [Property: Inner Diameter]
                                          (red edge = impact)
```

## Tech Stack

- **Streamlit** - Web UI framework
- **NetworkX** - Graph data structure
- **PyVis** - Interactive network visualization
- **lxml** - High-performance XML parsing
- **Pandas** - Data tables

## License

MIT License
