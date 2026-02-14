# Venn Diagram Comparator

A Flask web application for comparing multiple sets (up to 10) and visualizing common features using Venn diagrams and UpSet-style plots.

## Features

- **Multi-set Comparison**: Compare up to 10 sets simultaneously
- **Interactive Venn Diagrams**: Beautiful 2-set and 3-set Venn diagrams
- **UpSet-style Plots**: For 4+ sets, generates intersection matrix visualizations
- **Detailed Statistics**: View individual set sizes, pairwise intersections, common features, and unique features
- **Sample Data**: Quick-load sample data to test the application

## Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

## Usage

1. Run the Flask application:
```bash
python app.py
```

2. Open your browser and navigate to:
```
http://localhost:5000
```

3. Enter your data:
   - Add set labels (e.g., "Product A", "Product B")
   - Enter features (one per line or comma-separated)
   - Add up to 10 sets using the "+ Add Set" button

4. Click "Analyze" to generate visualizations and statistics

## Visualization Types

### 2 Sets
Traditional Venn diagram showing:
- Unique elements in each set
- Common elements between both sets

### 3 Sets
Traditional 3-circle Venn diagram showing all 7 possible regions

### 4+ Sets
UpSet-style intersection plot showing:
- Matrix of which sets participate in each intersection
- Bar chart of intersection sizes
- Top 20 intersections by size

## Statistics Provided

- **Individual Set Statistics**: Total features in each set
- **Common to All**: Features present in every set
- **Unique to Each Set**: Features found only in one specific set
- **Pairwise Intersections**: All 2-way set combinations
- **Detailed Lists**: Actual feature names in each category

## Example Use Cases

- **Product Feature Comparison**: Compare features across different product versions
- **Gene Analysis**: Find common genes across different samples
- **Survey Analysis**: Compare responses across different groups
- **Data Set Comparison**: Analyze common elements in multiple data sources
