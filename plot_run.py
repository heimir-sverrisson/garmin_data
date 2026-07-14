# /// script
# requires-python = ">=3.9"
# dependencies = [
#     "matplotlib",
#     "numpy",
# ]
# ///
import xml.etree.ElementTree as ET
import sys
import matplotlib.pyplot as plt
from datetime import datetime
import matplotlib.dates as mdates
from matplotlib.ticker import MultipleLocator
import csv
import os
import numpy as np
import glob
import argparse

def parse_tcx(file_path):
    namespaces = {
        'default': 'http://www.garmin.com/xmlschemas/TrainingCenterDatabase/v2',
        'ns3': 'http://www.garmin.com/xmlschemas/ActivityExtension/v2'
    }
    
    tree = ET.parse(file_path)
    root = tree.getroot()
    
    times = []
    heart_rates = []
    paces = []
    distances = []
    
    run_date = None
    start_dt = None
    
    # Find all trackpoints in the TCX file
    for trackpoint in root.findall('.//default:Trackpoint', namespaces):
        time_elem = trackpoint.find('default:Time', namespaces)
        hr_elem = trackpoint.find('default:HeartRateBpm/default:Value', namespaces)
        speed_elem = trackpoint.find('.//ns3:Speed', namespaces)
        dist_elem = trackpoint.find('default:DistanceMeters', namespaces)
        
        if time_elem is not None and hr_elem is not None and speed_elem is not None and dist_elem is not None:
            time_str = time_elem.text
            hr = int(hr_elem.text)
            speed_ms = float(speed_elem.text)
            dist_meters = float(dist_elem.text)
            
            # Parse time string e.g., "2026-06-27T12:15:56.000Z"
            dt = datetime.fromisoformat(time_str.replace('Z', '+00:00'))
            
            if start_dt is None:
                start_dt = dt
            
            # Grab the date of the run from the first trackpoint
            if run_date is None:
                run_date = dt.strftime('%Y-%m-%d')
                
            # Convert Speed (m/s) to Pace (min/km)
            if speed_ms > 0:
                pace = (1000 / speed_ms) / 60.0
                if pace < 30:  # ignore outliers slower than 30 min/km
                    minutes_since_start = (dt - start_dt).total_seconds() / 60.0
                    times.append(minutes_since_start)
                    heart_rates.append(hr)
                    paces.append(pace)
                    distances.append(dist_meters)
                    
    return run_date, times, heart_rates, paces, distances

def get_activities_summary(files_dir='files'):
    activities = []
    namespaces = {
        'default': 'http://www.garmin.com/xmlschemas/TrainingCenterDatabase/v2'
    }
    for file_path in glob.glob(os.path.join(files_dir, '*.tcx')):
        try:
            tree = ET.parse(file_path)
            root = tree.getroot()
            activity_elem = root.find('.//default:Activity', namespaces)
            if activity_elem is not None:
                sport = activity_elem.get('Sport', 'Unknown')
                lap_elem = activity_elem.find('.//default:Lap', namespaces)
                if lap_elem is not None:
                    start_time_str = lap_elem.get('StartTime', 'Unknown')
                    
                    dt = datetime.fromisoformat(start_time_str.replace('Z', '+00:00'))
                    dt_local = dt.astimezone()
                    local_time_str = dt_local.strftime('%Y-%m-%d %H:%M')
                    
                    activities.append({
                        'file': file_path,
                        'sport': sport,
                        'start_time': local_time_str,
                        'dt': dt
                    })
        except Exception:
            pass
    activities.sort(key=lambda x: x['dt'], reverse=True)
    return activities[:10]

def main():
    parser = argparse.ArgumentParser(description="Plot Garmin Run Data")
    parser.add_argument('-d', '--distance', action='store_true', help="Write the accumulative distance run from the start, one value every minute")
    parser.add_argument('-p', '--pace', action='store_true', help="Add pace to the graph")
    args = parser.parse_args()

    activities = get_activities_summary('files')
    if not activities:
        print("No activity files found in 'files' directory.")
        sys.exit(1)
        
    print("Recent Activities:")
    for i, act in enumerate(activities):
        print(f"{i+1}. Sport: {act['sport']}, Time: {act['start_time']}")
        
    choice = input("Enter the number of the activity to process: ")
    if not choice.strip():
        sys.exit(0)
    try:
        idx = int(choice) - 1
        if idx < 0 or idx >= len(activities):
            print("Invalid selection.")
            sys.exit(1)
    except ValueError:
        print("Invalid input.")
        sys.exit(1)
        
    file_path = activities[idx]['file']
    print(f"Processing {file_path}...")
    run_date, times, heart_rates, paces, distances = parse_tcx(file_path)
    
    if not run_date:
        print("No valid data found in the file.")
        sys.exit(1)
        
    if args.distance:
        csv_filename = f"{run_date}-run.csv"
        with open(csv_filename, 'w', newline='') as csvfile:
            csvwriter = csv.writer(csvfile)
            csvwriter.writerow(['Minute', 'Distance (meters)'])
            next_minute = 1
            for t, d in zip(times, distances):
                while t >= next_minute:
                    csvwriter.writerow([next_minute, f"{d:.2f}"])
                    next_minute += 1
        print(f"Distance data saved to {csv_filename}")
        
    # Create the plot with 2 y-axes, sized for 8.5x11 landscape
    fig, ax1 = plt.subplots(figsize=(11, 8.5))
    
    # Plot Heart Rate
    color = 'black'
    ax1.set_xlabel('Time (minutes)')
    ax1.set_ylabel('Heart Rate (bpm)', color=color)
    ax1.plot(times, heart_rates, color=color, linestyle='-', linewidth=2, label='Heart Rate')
    ax1.tick_params(axis='y', labelcolor=color)
    
    # Set tick locators for grid
    ax1.xaxis.set_major_locator(MultipleLocator(5))
    ax1.yaxis.set_major_locator(MultipleLocator(10))
    
    # Enable grid on ax1
    ax1.grid(True, which='major', axis='both', linestyle='--', alpha=0.6)
    
    # Read HR zones and add heavier horizontal lines
    if os.path.exists('hr_zones.csv'):
        zone_starts = []
        with open('hr_zones.csv', 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                zone_starts.append(float(row['start']))
        
        zone_starts.sort()
        max_hr_reached = max(heart_rates) if heart_rates else 0
        
        upper_bound = None
        zones_to_draw = []
        
        for start in zone_starts:
            if start <= max_hr_reached:
                zones_to_draw.append(start)
            else:
                upper_bound = start
                zones_to_draw.append(start)
                break
                
        for hr_val in zones_to_draw:
            ax1.axhline(hr_val, color='gray', linestyle='-', linewidth=1.5, alpha=0.8)
            
        if upper_bound is not None:
            # Retain bottom limit but cap top limit
            bottom, _ = ax1.get_ylim()
            ax1.set_ylim(bottom=bottom, top=upper_bound)
    
    if args.pace:
        # Plot Pace on secondary y-axis
        ax2 = ax1.twinx()
        color = 'black'
        ax2.set_ylabel('Pace (min/km)', color=color)
        
        # Calculate 11-point moving average for pace
        if len(paces) >= 11:
            smoothed_paces = np.convolve(paces, np.ones(11)/11, mode='valid')
            # Center the time axis for the moving average (length decreases by 10)
            pace_times = times[5:-5]
        else:
            smoothed_paces = paces
            pace_times = times
            
        # Using alpha to make it a bit transparent so it doesn't clash too heavily
        ax2.plot(pace_times, smoothed_paces, color=color, linestyle='--', alpha=0.7, linewidth=1.5, label='Pace (11-pt avg)')
        ax2.tick_params(axis='y', labelcolor=color)
        
        # Invert Pace axis so faster pace (lower number) is higher up on the graph
        ax2.invert_yaxis()
        
        plt.title(f'Run on {run_date} - Heart Rate and Pace')
    else:
        plt.title(f'Run on {run_date} - Heart Rate')
    fig.tight_layout()
    
    # Save the plot
    output_filename = f"{run_date}-run.png"
    plt.savefig(output_filename, dpi=300)
    print(f"Plot saved to {output_filename}")

if __name__ == '__main__':
    main()
