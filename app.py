"""
Flask Venn Diagram Application
Compare up to 10 sets with interactive Venn diagrams and multi-group analysis
"""

from flask import Flask, render_template, request, jsonify
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib_venn import venn2, venn3
import matplotlib.patches as mpatches
from matplotlib.patches import Circle, Wedge, Polygon
import base64
from io import BytesIO
from itertools import combinations
import json
import numpy as np

app = Flask(__name__)


def generate_all_combinations(sets_data, labels):
    """Generate all possible combinations and their intersections"""
    n = len(sets_data)
    all_combinations = {}
    
    # Generate all possible non-empty combinations
    for r in range(1, n + 1):
        for combo in combinations(range(n), r):
            combo_key = ','.join(str(i) for i in combo)
            combo_labels = [labels[i] for i in combo]
            
            # Calculate intersection of all sets in this combination
            intersect = sets_data[combo[0]].copy()
            for idx in combo[1:]:
                intersect = intersect & sets_data[idx]
            
            # For pure intersection (not in other sets), remove elements from non-selected sets
            if len(combo) < n:
                pure_intersect = intersect.copy()
                for other_idx in range(n):
                    if other_idx not in combo:
                        pure_intersect = pure_intersect - sets_data[other_idx]
            else:
                pure_intersect = intersect
            
            all_combinations[combo_key] = {
                'label': ' + '.join(combo_labels),
                'sets': combo_labels,
                'set_indices': list(combo),
                'intersection_all': list(intersect),
                'intersection_count': len(intersect),
                'pure_intersection': list(pure_intersect),
                'pure_count': len(pure_intersect),
                'size': len(combo)
            }
    
    return all_combinations


def generate_venn_diagram(sets_data, labels, highlight_sets=None):
    """Generate Venn diagram based on number of sets"""
    n = len(sets_data)
    
    if n < 2:
        return None, None, "Need at least 2 sets to create a Venn diagram"
    
    if n == 2:
        return generate_venn2(sets_data, labels, highlight_sets)
    elif n == 3:
        return generate_venn3(sets_data, labels, highlight_sets)
    else:
        return generate_radial_venn(sets_data, labels, highlight_sets)


def generate_venn2(sets_data, labels, highlight_sets=None):
    """Generate 2-set Venn diagram with region data"""
    set1, set2 = sets_data[0], sets_data[1]
    
    # Calculate regions
    only_1 = set1 - set2
    only_2 = set2 - set1
    intersection = set1 & set2
    
    region_data = {
        '0': {'label': labels[0], 'items': list(set1), 'count': len(set1), 'sets': [0]},
        '1': {'label': labels[1], 'items': list(set2), 'count': len(set2), 'sets': [1]},
        '0,1': {'label': f'{labels[0]} ∩ {labels[1]}', 'items': list(intersection), 'count': len(intersection), 'sets': [0, 1]},
        'pure_0': {'label': f'Only {labels[0]}', 'items': list(only_1), 'count': len(only_1), 'sets': [0]},
        'pure_1': {'label': f'Only {labels[1]}', 'items': list(only_2), 'count': len(only_2), 'sets': [1]}
    }
    
    fig, ax = plt.subplots(figsize=(12, 10))
    
    # Highlight if specific sets selected
    if highlight_sets and len(highlight_sets) == 2:
        colors = ['#ff6b6b', '#4ecdc4']
    else:
        colors = ['#ff9999', '#99ccff']
    
    v = venn2([set1, set2], set_labels=labels[:2], ax=ax, set_colors=colors, alpha=0.7)
    
    if v:
        # Region 10 - only set1
        label = v.get_label_by_id('10')
        if label:
            label.set_fontsize(16)
            label.set_weight('bold')
            label.set_text(f"{len(only_1)}\n({len(set1)})")
        
        # Region 01 - only set2
        label = v.get_label_by_id('01')
        if label:
            label.set_fontsize(16)
            label.set_weight('bold')
            label.set_text(f"{len(only_2)}\n({len(set2)})")
        
        # Region 11 - intersection
        label = v.get_label_by_id('11')
        if label:
            label.set_fontsize(18)
            label.set_weight('bold')
            label.set_color('#d32f2f')
            label.set_text(str(len(intersection)))
    
    # Add legend
    legend_text = f"Top = Unique | Bottom = Total"
    ax.text(0.5, -0.05, legend_text, transform=ax.transAxes, ha='center', fontsize=10, style='italic')
    ax.set_title(f'{labels[0]} vs {labels[1]} Comparison\n(Click regions below to see features)', fontsize=14, pad=20)
    
    return fig_to_base64(fig), region_data, None


def generate_venn3(sets_data, labels, highlight_sets=None):
    """Generate 3-set Venn diagram with region data"""
    set1, set2, set3 = sets_data[0], sets_data[1], sets_data[2]
    
    # Calculate all 7 regions
    only_1 = set1 - set2 - set3
    only_2 = set2 - set1 - set3
    only_3 = set3 - set1 - set2
    only_12 = (set1 & set2) - set3
    only_13 = (set1 & set3) - set2
    only_23 = (set2 & set3) - set1
    all_three = set1 & set2 & set3
    
    region_data = {
        '0': {'label': labels[0], 'items': list(set1), 'count': len(set1), 'sets': [0]},
        '1': {'label': labels[1], 'items': list(set2), 'count': len(set2), 'sets': [1]},
        '2': {'label': labels[2], 'items': list(set3), 'count': len(set3), 'sets': [2]},
        '0,1': {'label': f'{labels[0]} ∩ {labels[1]}', 'items': list(set1 & set2), 'count': len(set1 & set2), 'sets': [0, 1]},
        '0,2': {'label': f'{labels[0]} ∩ {labels[2]}', 'items': list(set1 & set3), 'count': len(set1 & set3), 'sets': [0, 2]},
        '1,2': {'label': f'{labels[1]} ∩ {labels[2]}', 'items': list(set2 & set3), 'count': len(set2 & set3), 'sets': [1, 2]},
        '0,1,2': {'label': f'{labels[0]} ∩ {labels[1]} ∩ {labels[2]}', 'items': list(all_three), 'count': len(all_three), 'sets': [0, 1, 2]},
        'pure_0': {'label': f'Only {labels[0]}', 'items': list(only_1), 'count': len(only_1), 'sets': [0]},
        'pure_1': {'label': f'Only {labels[1]}', 'items': list(only_2), 'count': len(only_2), 'sets': [1]},
        'pure_2': {'label': f'Only {labels[2]}', 'items': list(only_3), 'count': len(only_3), 'sets': [2]},
    }
    
    fig, ax = plt.subplots(figsize=(14, 12))
    
    colors = ['#ff9999', '#99ff99', '#9999ff']
    v = venn3([set1, set2, set3], set_labels=labels[:3], ax=ax, set_colors=colors, alpha=0.6)
    
    if v:
        region_labels = {
            '100': (len(only_1), len(set1)),
            '010': (len(only_2), len(set2)),
            '001': (len(only_3), len(set3)),
            '110': (len(only_12), len(set1 & set2)),
            '101': (len(only_13), len(set1 & set3)),
            '011': (len(only_23), len(set2 & set3)),
            '111': (len(all_three), len(all_three))
        }
        
        for subset, (pure, total) in region_labels.items():
            label = v.get_label_by_id(subset)
            if label:
                label.set_fontsize(13)
                label.set_weight('bold')
                if subset == '111':
                    label.set_text(f"★\n{pure}")
                    label.set_color('#d32f2f')
                    label.set_fontsize(16)
                else:
                    label.set_text(f"{pure}\n({total})")
    
    ax.text(0.5, -0.02, "★ = Common to All | Top = Pure | Bottom = Total", transform=ax.transAxes, ha='center', fontsize=10, style='italic')
    ax.set_title(f'Three-Way Comparison\n(Click regions below to see features)', fontsize=14, pad=20)
    
    return fig_to_base64(fig), region_data, None


def generate_radial_venn(sets_data, labels, highlight_sets=None):
    """Generate radial Venn diagram for 4+ sets"""
    n = len(sets_data)
    
    fig, ax = plt.subplots(figsize=(16, 14))
    ax.set_xlim(-1.8, 1.8)
    ax.set_ylim(-1.8, 1.8)
    ax.set_aspect('equal')
    ax.axis('off')
    
    # Calculate region data
    region_data = {}
    all_combinations = generate_all_combinations(sets_data, labels)
    
    for key, data in all_combinations.items():
        region_data[key] = {
            'label': data['label'],
            'items': data['intersection_all'],
            'count': data['intersection_count'],
            'pure_items': data['pure_intersection'],
            'pure_count': data['pure_count'],
            'sets': data['set_indices']
        }
    
    # Draw sets in a circle
    angles = np.linspace(0, 2 * np.pi, n, endpoint=False)
    radius = 0.9
    positions = [(radius * np.cos(a), radius * np.sin(a)) for a in angles]
    
    colors = plt.cm.Set3(np.linspace(0, 1, max(n, 3)))
    
    # Draw set circles
    for i, (x, y) in enumerate(positions):
        circle = Circle((x, y), 0.45, color=colors[i], alpha=0.25, ec=colors[i], linewidth=3)
        ax.add_patch(circle)
        
        # Label
        label_x = 1.25 * np.cos(angles[i])
        label_y = 1.25 * np.sin(angles[i])
        ax.text(label_x, label_y, f"{labels[i]}\n({len(sets_data[i])})", 
                ha='center', va='center', fontsize=10, weight='bold',
                bbox=dict(boxstyle='round,pad=0.3', facecolor='white', edgecolor=colors[i], linewidth=2))
    
    # Draw intersection regions
    max_display = min(20, len([k for k, v in region_data.items() if v['pure_count'] > 0]))
    displayed = 0
    
    # Sort by pure count
    sorted_regions = sorted(region_data.items(), key=lambda x: x[1]['pure_count'], reverse=True)
    
    for key, data in sorted_regions:
        if data['pure_count'] == 0:
            continue
        
        sets_in_region = data['sets']
        
        # Calculate position (centroid of participating sets)
        participating_pos = [positions[i] for i in sets_in_region]
        centroid_x = sum(p[0] for p in participating_pos) / len(participating_pos)
        centroid_y = sum(p[1] for p in participating_pos) / len(participating_pos)
        
        # Scale towards center for visibility
        dist = np.sqrt(centroid_x**2 + centroid_y**2)
        if dist > 0:
            target_dist = 0.3 + 0.4 * (dist / radius)
            centroid_x = centroid_x / dist * target_dist
            centroid_y = centroid_y / dist * target_dist
        
        # Size based on count
        max_count = max(v['pure_count'] for v in region_data.values())
        bubble_size = 0.1 + 0.12 * (data['pure_count'] / max_count if max_count > 0 else 0)
        
        # Color blend
        if len(sets_in_region) == 1:
            color = colors[sets_in_region[0]]
        else:
            blended = np.mean([colors[i] for i in sets_in_region], axis=0)
            color = blended
        
        circle = Circle((centroid_x, centroid_y), bubble_size, color=color, alpha=0.7, 
                       ec='black', linewidth=2)
        ax.add_patch(circle)
        
        # Text
        ax.text(centroid_x, centroid_y, f"{data['pure_count']}", ha='center', va='center',
                fontsize=11, weight='bold', color='black')
        
        displayed += 1
        if displayed >= 25:
            break
    
    # Center - common to all
    common_all = sets_data[0]
    for s in sets_data[1:]:
        common_all = common_all & s
    
    if len(common_all) > 0:
        center_circle = Circle((0, 0), 0.18, color='#ff6b6b', alpha=0.8, ec='darkred', linewidth=3)
        ax.add_patch(center_circle)
        ax.text(0, 0, f"★\n{len(common_all)}", ha='center', va='center',
                fontsize=14, weight='bold', color='white')
    
    title_suffix = f"({len(highlight_sets)} groups selected)" if highlight_sets else f"({n} sets)"
    ax.set_title(f'Radial Venn Diagram {title_suffix}\n★ = Common to All | Click regions below', fontsize=14, pad=20)
    
    return fig_to_base64(fig), region_data, None


def generate_graph_structure(sets_data, labels):
    """Generate network graph showing relationships"""
    n = len(sets_data)
    
    fig, ax = plt.subplots(figsize=(16, 14))
    ax.set_xlim(-2.2, 2.2)
    ax.set_ylim(-2.2, 2.2)
    ax.axis('off')
    
    # Node positions
    angles = np.linspace(0, 2 * np.pi, n, endpoint=False)
    radius = 1.5
    positions = [(radius * np.cos(a), radius * np.sin(a)) for a in angles]
    
    colors = plt.cm.Set3(np.linspace(0, 1, max(n, 3)))
    
    # Draw edges (all pairwise intersections)
    max_inter = 0
    pairwise_data = []
    for i, j in combinations(range(n), 2):
        inter = sets_data[i] & sets_data[j]
        pairwise_data.append((i, j, len(inter), inter))
        max_inter = max(max_inter, len(inter))
    
    for i, j, count, _ in pairwise_data:
        if count > 0:
            x1, y1 = positions[i]
            x2, y2 = positions[j]
            
            linewidth = 1.5 + 6 * (count / max_inter if max_inter > 0 else 0)
            alpha = 0.3 + 0.5 * (count / max_inter if max_inter > 0 else 0)
            
            ax.plot([x1, x2], [y1, y2], 'k-', linewidth=linewidth, alpha=alpha)
            
            mid_x, mid_y = (x1 + x2) / 2, (y1 + y2) / 2
            offset = 0.15
            ax.text(mid_x + offset, mid_y + offset, str(count), ha='center', va='center',
                   fontsize=9, weight='bold',
                   bbox=dict(boxstyle='circle', facecolor='white', edgecolor='gray', linewidth=1))
    
    # Draw nodes
    for i, (x, y) in enumerate(positions):
        circle = Circle((x, y), 0.3, color=colors[i], alpha=0.8, ec='black', linewidth=2)
        ax.add_patch(circle)
        ax.text(x, y, f'{labels[i]}\n({len(sets_data[i])})', ha='center', va='center',
                fontsize=10, weight='bold')
    
    ax.set_title('Set Relationship Network\n(Line thickness = intersection size)', fontsize=14, pad=20)
    
    return fig_to_base64(fig)


def analyze_multi_groups(sets_data, labels, group_selections):
    """Analyze multiple specific groups"""
    results = []
    
    for group in group_selections:
        indices = group['indices']
        group_label = group['label']
        
        if len(indices) < 2:
            continue
        
        selected_sets = [sets_data[i] for i in indices]
        selected_labels = [labels[i] for i in indices]
        
        # Calculate common among these sets
        common = selected_sets[0].copy()
        for s in selected_sets[1:]:
            common = common & s
        
        # Calculate unique to this group
        other_sets = [sets_data[i] for i in range(len(sets_data)) if i not in indices]
        unique = common.copy()
        for s in other_sets:
            unique = unique - s
        
        results.append({
            'label': group_label,
            'sets': selected_labels,
            'common_count': len(common),
            'common_items': list(common),
            'unique_count': len(unique),
            'unique_items': list(unique)
        })
    
    return results


def fig_to_base64(fig):
    """Convert matplotlib figure to base64 string"""
    buf = BytesIO()
    fig.savefig(buf, format='png', bbox_inches='tight', dpi=120)
    buf.seek(0)
    img_base64 = base64.b64encode(buf.read()).decode('utf-8')
    plt.close(fig)
    return img_base64


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/analyze', methods=['POST'])
def analyze():
    try:
        data = request.get_json()
        sets_input = data.get('sets', [])
        
        if len(sets_input) < 2:
            return jsonify({
                'success': False,
                'error': 'Please provide at least 2 sets for comparison'
            })
        
        if len(sets_input) > 10:
            return jsonify({
                'success': False,
                'error': 'Maximum 10 sets allowed'
            })
        
        # Parse sets
        sets_data = []
        labels = []
        
        for item in sets_input:
            label = item.get('label', f'Set {len(labels) + 1}')
            features = item.get('features', [])
            
            if isinstance(features, str):
                features = [f.strip() for f in features.replace(',', '\n').split('\n') if f.strip()]
            
            sets_data.append(set(features))
            labels.append(label)
        
        # Generate all combinations data
        all_combinations = generate_all_combinations(sets_data, labels)
        
        # Generate visualization
        img_data, region_data, error = generate_venn_diagram(sets_data, labels)
        
        if error:
            return jsonify({'success': False, 'error': error})
        
        # Generate graph
        graph_img = generate_graph_structure(sets_data, labels)
        
        return jsonify({
            'success': True,
            'image': img_data,
            'graph_image': graph_img,
            'region_data': region_data,
            'all_combinations': all_combinations,
            'labels': labels
        })
        
    except Exception as e:
        import traceback
        return jsonify({
            'success': False,
            'error': str(e),
            'traceback': traceback.format_exc()
        })


@app.route('/analyze-custom', methods=['POST'])
def analyze_custom():
    """Analyze specific selected sets"""
    try:
        data = request.get_json()
        sets_input = data.get('sets', [])
        selected_indices = data.get('selected_indices', [])
        
        if len(selected_indices) < 2:
            return jsonify({
                'success': False,
                'error': 'Please select at least 2 sets'
            })
        
        # Parse all sets
        sets_data = []
        labels = []
        
        for item in sets_input:
            label = item.get('label', f'Set {len(labels) + 1}')
            features = item.get('features', [])
            
            if isinstance(features, str):
                features = [f.strip() for f in features.replace(',', '\n').split('\n') if f.strip()]
            
            sets_data.append(set(features))
            labels.append(label)
        
        # Get selected data
        selected_sets = [sets_data[i] for i in selected_indices]
        selected_labels = [labels[i] for i in selected_indices]
        
        # Generate combinations for selected
        all_combinations = generate_all_combinations(selected_sets, selected_labels)
        
        # Generate visualization
        img_data, region_data, error = generate_venn_diagram(selected_sets, selected_labels)
        
        if error:
            return jsonify({'success': False, 'error': error})
        
        return jsonify({
            'success': True,
            'image': img_data,
            'region_data': region_data,
            'all_combinations': all_combinations,
            'selected_labels': selected_labels,
            'selected_indices': selected_indices
        })
        
    except Exception as e:
        import traceback
        return jsonify({
            'success': False,
            'error': str(e),
            'traceback': traceback.format_exc()
        })


@app.route('/get-region-features', methods=['POST'])
def get_region_features():
    """Get features for a specific region"""
    try:
        data = request.get_json()
        sets_input = data.get('sets', [])
        region_key = data.get('region_key', '')
        selected_indices = data.get('selected_indices', None)
        
        # Parse sets
        sets_data = []
        labels = []
        
        for item in sets_input:
            label = item.get('label', f'Set {len(labels) + 1}')
            features = item.get('features', [])
            
            if isinstance(features, str):
                features = [f.strip() for f in features.replace(',', '\n').split('\n') if f.strip()]
            
            sets_data.append(set(features))
            labels.append(label)
        
        # Use selected indices if provided
        if selected_indices:
            sets_data = [sets_data[i] for i in selected_indices]
            labels = [labels[i] for i in selected_indices]
        
        # Parse region key (e.g., "0,1,2" means sets 0, 1, and 2)
        if region_key.startswith('pure_'):
            region_indices = [int(x) for x in region_key.replace('pure_', '').split(',')]
            # Calculate pure intersection
            result = sets_data[region_indices[0]].copy()
            for idx in region_indices[1:]:
                result = result & sets_data[idx]
            # Remove elements from other sets
            for i in range(len(sets_data)):
                if i not in region_indices:
                    result = result - sets_data[i]
        else:
            region_indices = [int(x) for x in region_key.split(',')]
            # Calculate intersection of all specified sets
            result = sets_data[region_indices[0]].copy()
            for idx in region_indices[1:]:
                result = result & sets_data[idx]
        
        region_labels = [labels[i] for i in region_indices]
        
        return jsonify({
            'success': True,
            'features': sorted(list(result)),
            'label': ' + '.join(region_labels),
            'count': len(result)
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
