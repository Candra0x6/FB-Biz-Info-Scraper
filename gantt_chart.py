import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

# Data for FCFS Scheduling
processes = {
   'P9': (1, 11),
    'P4': (11, 15),
    'P6': (15, 17),
    'P11': (17, 22),
    'P5': (22, 24),
    'P8': (24, 45),
    'P10': (34, 95),
    'P14': (40, 50),
    'P7': (11, 60),
    'P13': (60, 144),
    'P15': (95, 108),
    'P2': (28, 178),
    'P12': (45, 205),
    'P1': (22, 210),
    'P3': (185, 211),
}

# Create figure and axis
fig, ax = plt.subplots(figsize=(16, 8))

# Colors for different processes
colors = plt.cm.Set3.colors

# Draw the Gantt chart
y_pos = 0
process_positions = {}

for idx, (process, (start, end)) in enumerate(processes.items()):
    duration = end - start
    color = colors[idx % len(colors)]
    
    # Draw the bar
    ax.barh(y_pos, duration, left=start, height=0.6, 
            color=color, edgecolor='black', linewidth=1.5)
    
    # Add process label inside the bar
    ax.text(start + duration/2, y_pos, process, 
            ha='center', va='center', fontsize=10, fontweight='bold')
    
    # Store position for y-axis labels
    process_positions[process] = y_pos
    y_pos += 1

# Customize the chart
ax.set_xlabel('Time', fontsize=12, fontweight='bold')
ax.set_ylabel('Processes', fontsize=12, fontweight='bold')
ax.set_title('Round Robin Scheduling (Q = 10) - Gantt Chart', fontsize=16, fontweight='bold', pad=20)

# Set y-axis labels
ax.set_yticks(list(process_positions.values()))
ax.set_yticklabels(list(process_positions.keys()))

# Set x-axis limits and grid
ax.set_xlim(0, max([end for start, end in processes.values()]) + 5)
ax.grid(True, axis='x', alpha=0.3, linestyle='--')

# Add vertical lines at major time points
major_times = [0, 50, 100, 150, 200, 228]
for time in major_times:
    ax.axvline(x=time, color='gray', linestyle='-', alpha=0.2, linewidth=0.8)

# Invert y-axis to show first process at top
ax.invert_yaxis()

# Tight layout
plt.tight_layout()

# Save the figure
plt.savefig('fcfs_gantt_chart.png', dpi=300, bbox_inches='tight')
print("Gantt chart saved as 'fcfs_gantt_chart.png'")

# Show the plot
plt.show()
