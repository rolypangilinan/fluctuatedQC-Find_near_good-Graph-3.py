#%%

# CREATE FLUCTUATION COUNTER
# WITH GRAPHICAL DISPLAY OF DATA
# FINAL WORKING VERSION WITH FLUCTUATION COUNTER AND LARGER STATUS BOX
# FIND NEAR GOOD FLUCTUATION DETECTION
# RED BOX FOR NO FLUCTUATION DETECTED, GREEN BOX FOR FLUCTUATION DETECTED
# FutureWarning: The behavior of DataFrame concatenation with empty or all-NA entries is deprecated. In a future version, this will no longer exclude empty or all-NA columns when determining the result dtypes. To retain the old behavior, exclude the relevant entries before the concat operation.
#   compiledFrame = pd.concat([compiledFrame, new_data], ignore_index=True)

# UNLIMITED CHANGE MODEL
# WORKING, WITH TKINTER, REAL TIME MONITORING, WITH RED BOX FLUCTUATION DETECTED
# NOW WITH MODEL CHANGE DETECTION AND SERIAL No. DISPLAY
# UPDATED TO HANDLE FUTUREWARNING FOR DATAFRAME CONCATENATION
# ADDED FLUCTUATION COUNTER AND LARGER STATUS BOX

import pandas as pd
import tkinter as tk
from tkinter import ttk
import os
import time
from datetime import datetime
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

class FileChangeHandler(FileSystemEventHandler):
    def __init__(self, callback):
        self.callback = callback
    
    def on_modified(self, event):
        if event.src_path.endswith('.csv'):
            self.callback()

class FluctuationMonitor:
    def __init__(self, root):
        self.root = root
        self.root.title("Fluctuation Status Monitor")
        self.root.geometry("1000x1000")  # Increased window size for larger status box
        
        self.status_vars = {}
        self.status_labels = {}
        self.current_model = None
        self.last_date = None
        self.last_good_values = {}  # To store last non-fluctuated values
        self.last_good_serial = None  # To store last non-fluctuated serial
        self.fluctuation_count = 0  # Counter for fluctuations
        
        # Main container frame
        self.main_frame = ttk.Frame(root, padding="10")
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Top frame for status displays
        self.top_frame = ttk.Frame(self.main_frame)
        self.top_frame.pack(fill=tk.X)
        
        # Left frame for status information
        self.left_frame = ttk.Frame(self.top_frame)
        self.left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Title label
        ttk.Label(self.left_frame, text="Fluctuation Status Monitor", 
                 font=('Arial', 14, 'bold')).pack(pady=10)
        
        # Add Serial Number display
        self.serial_display = tk.Label(self.left_frame, text="SERIAL No.", 
                                      font=('Arial', 16, 'bold'), fg="blue")
        self.serial_display.pack(pady=5)
        
        # Add Previous Reference Serial display
        self.ref_serial_display = tk.Label(self.left_frame, text="PREVIOUS REF SN: N/A", 
                                         font=('Arial', 12), fg="green")
        self.ref_serial_display.pack(pady=5)
        
        # Add the large status box (now taller)
        self.status_box = tk.Canvas(self.left_frame, width=400, height=200,  # Increased height
                                   bg="gray", highlightthickness=2, 
                                   highlightbackground="black")
        self.status_box.pack(pady=20)
        
        # Main status text (positioned higher in the box)
        self.status_text = self.status_box.create_text(200, 70, text="NO FLUCTUATION DETECTED", 
                                                     font=('Arial', 16, 'bold'), fill="white", anchor="center")
        
        # Fluctuation counter text (positioned below main status)
        self.counter_text = self.status_box.create_text(200, 120, text="Fluctuations: 0/8", 
                                                      font=('Arial', 12), fill="white", anchor="center")
        
        # Right frame for graph
        self.right_frame = ttk.Frame(self.top_frame)
        self.right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # Create the graph
        self.create_graph()
        
        # Detailed measurements frame
        self.details_frame = ttk.Frame(self.main_frame)
        self.details_frame.pack(fill=tk.BOTH, expand=True)
        
        # Create display sections
        self.create_section("50Hz Measurements", [
            "50Hz WATTAGE FLUCTUATED",
            "50Hz AIR VOLUME FLUCTUATED",
            "50Hz CLOSED PRESSURE FLUCTUATED",
            "50Hz AMPERAGE FLUCTUATED"
        ])
        
        ttk.Separator(self.details_frame, orient='horizontal').pack(fill='x', pady=10)
        
        self.create_section("60Hz Measurements", [
            "60Hz WATTAGE FLUCTUATED",
            "60Hz AIR VOLUME FLUCTUATED",
            "60Hz CLOSED PRESSURE FLUCTUATED",
            "60Hz AMPERAGE FLUCTUATED"
        ])
        
        # Control buttons
        button_frame = ttk.Frame(self.main_frame)
        button_frame.pack(pady=10)
        ttk.Button(button_frame, text="Refresh Values", 
                  command=self.process_and_update).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Reset All", 
                  command=self.reset_all_fluctuations).pack(side=tk.LEFT, padx=5)
        
        # Initialize file monitoring
        # self.file_path = r"\\192.168.2.19\general\INSPECTION-MACHINE\HP2\log508_ATU006_2508.csv"  # HP2 file path
        # self.file_path = r"\\192.168.2.19\general\INSPECTION-MACHINE\HP1\log008_ATU003_2508.csv"  # HP1 file path
        self.file_path = r"\\192.168.2.19\ai_team\INDIVIDUAL FOLDER\June-San\p2LTG\p2LTG_TransferData\OTHER PROJECT\log507_ATU006_2507.csv" # FALSE TEST        
        self.last_modified = os.path.getmtime(self.file_path)
        
        event_handler = FileChangeHandler(self.check_file_update)
        self.observer = Observer()
        self.observer.schedule(event_handler, os.path.dirname(self.file_path))
        self.observer.start()
        
        # Initial processing
        self.process_and_update()
        
        # Schedule periodic checks (fallback)
        self.root.after(1000, self.periodic_check)
    
    def create_graph(self):
        """Create the matplotlib graph for displaying fluctuation values"""
        self.fig, self.ax = plt.subplots(figsize=(6, 4))
        self.ax.set_title('Fluctuation Values')
        self.ax.set_ylabel('Fluctuation Amount')
        self.ax.grid(True)
        
        # Fluctuation measurements to display
        self.fluctuation_measurements = [
            '50Hz WATTAGE', '50Hz AIR VOLUME', '50Hz CLOSED PRESSURE', '50Hz AMPERAGE',
            '60Hz WATTAGE', '60Hz AIR VOLUME', '60Hz CLOSED PRESSURE', '60Hz AMPERAGE'
        ]
        
        # Initial empty data
        self.fluctuation_values = [0] * len(self.fluctuation_measurements)
        
        # Create initial bar chart
        self.bars = self.ax.bar(self.fluctuation_measurements, self.fluctuation_values, color='skyblue')
        self.ax.set_xticklabels(self.fluctuation_measurements, rotation=45, ha='right')
        
        # Draw threshold line
        self.ax.axhline(y=5.0, color='r', linestyle='--', linewidth=1)
        self.ax.text(0, 5.0, ' Threshold (5.0)', color='r', va='center', ha='left', backgroundcolor='white')
        
        # Embed the graph in Tkinter
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.right_frame)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    def update_graph(self, last_row):
        """Update the graph with new fluctuation values"""
        try:
            # Clear the previous bars
            self.ax.clear()
            
            # Get the current fluctuation values from the last row
            self.fluctuation_values = [
                last_row['50Hz WATTAGE FLUCTUATED'],
                last_row['50Hz AIR VOLUME FLUCTUATED'],
                last_row['50Hz CLOSED PRESSURE FLUCTUATED'],
                last_row['50Hz AMPERAGE FLUCTUATED'],
                last_row['60Hz WATTAGE FLUCTUATED'],
                last_row['60Hz AIR VOLUME FLUCTUATED'],
                last_row['60Hz CLOSED PRESSURE FLUCTUATED'],
                last_row['60Hz AMPERAGE FLUCTUATED']
            ]
            
            # Create new bars with updated fluctuation values
            self.bars = self.ax.bar(self.fluctuation_measurements, self.fluctuation_values, color='skyblue')
            
            # Set labels and title
            self.ax.set_title('Fluctuation Values')
            self.ax.set_ylabel('Fluctuation Amount')
            self.ax.grid(True)
            self.ax.set_xticklabels(self.fluctuation_measurements, rotation=45, ha='right')
            
            # Update the y-axis limits
            max_value = max(self.fluctuation_values) if max(self.fluctuation_values) > 0 else 10
            self.ax.set_ylim(0, max_value * 1.1)
            
            # Add fluctuation value labels on top of bars
            for bar in self.bars:
                height = bar.get_height()
                self.ax.text(bar.get_x() + bar.get_width()/2., height,
                            f'{height:.2f}',
                            ha='center', va='bottom')
            
            # Draw threshold line
            self.ax.axhline(y=5.0, color='r', linestyle='--', linewidth=1)
            self.ax.text(0, 5.0, ' Threshold (5.0)', color='r', va='center', ha='left', backgroundcolor='white')
            
            # Redraw the canvas
            self.canvas.draw()
        except Exception as e:
            print(f"Error updating graph: {e}")
    
    def update_status_box(self, has_fluctuation, count=0):
        """Update the large status box based on fluctuation presence"""
        if has_fluctuation:
            self.status_box.configure(bg="red")
            self.status_box.itemconfig(self.status_text, text="FLUCTUATION DETECTED!")
            self.status_box.itemconfig(self.counter_text, text=f"Fluctuations: {count}/8")
        else:
            self.status_box.configure(bg="green")
            self.status_box.itemconfig(self.status_text, text="NO FLUCTUATION DETECTED")
            self.status_box.itemconfig(self.counter_text, text="Fluctuations: 0/8")
    
    def periodic_check(self):
        self.check_file_update()
        self.root.after(1000, self.periodic_check)
    
    def check_file_update(self):
        try:
            current_modified = os.path.getmtime(self.file_path)
            if current_modified > self.last_modified:
                self.last_modified = current_modified
                self.process_and_update()
        except:
            pass
    
    def process_and_update(self):
        global compiledFrame, output_path
        
        try:
            # Re-run the data processing
            dataList = []
            pd.set_option('display.max_columns', None)

            try:
                df = pd.read_csv(self.file_path, encoding='latin1')
            except UnicodeDecodeError:
                df = pd.read_csv(self.file_path, encoding='ISO-8859-1', error='replace')

            df.columns = df.columns.str.strip()
            
            # Fix invalid time values (25:07:15 -> 01:07:15)
            def fix_time(time_str):
                try:
                    hours, minutes, seconds = map(int, time_str.split(':'))
                    if hours >= 24:
                        hours = hours % 24
                        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
                    return time_str
                except:
                    return time_str
            
            df['TIME'] = df['TIME'].apply(fix_time)
            
            # Create datetime with more flexible parsing
            df['DATETIME'] = pd.to_datetime(
                df['DATE'] + ' ' + df['TIME'],
                dayfirst=True,
                format='mixed',
                errors='coerce'
            )
            
            # Drop rows with invalid datetime
            df = df.dropna(subset=['DATETIME'])
            df = df.sort_values('DATETIME')

            emptyColumn = [
                "DATE", "TIME", "MODEL CODE", "TYPE", "BARCODE", "SERIAL No.", "PASS/NG",
                "50Hz WATTAGE", "50Hz WATTAGE FLUCTUATED",
                "50Hz AIR VOLUME", "50Hz AIR VOLUME FLUCTUATED",
                "50Hz CLOSED PRESSURE", "50Hz CLOSED PRESSURE FLUCTUATED",
                "50Hz AMPERAGE", "50Hz AMPERAGE FLUCTUATED",
                "60Hz WATTAGE", "60Hz WATTAGE FLUCTUATED",
                "60Hz AIR VOLUME", "60Hz AIR VOLUME FLUCTUATED",
                "60Hz CLOSED PRESSURE", "60Hz CLOSED PRESSURE FLUCTUATED",
                "60Hz AMPERAGE", "60Hz AMPERAGE FLUCTUATED",
                "REFERENCE SERIAL"
            ]
            compiledFrame = pd.DataFrame(columns=emptyColumn)

            df = df[(~df["MODEL CODE"].isin(['120HP1000M', '60CAT0203M']))]
            df = df[(~df["TYPE"].isin(['T', 'D', 'A']))]
            df = df[(~df["PASS/NG"].isin([0]))]

            previous_values = {
                '50Hz_WATTAGE': None,
                '50Hz_AIR_VOLUME': None,
                '50Hz_CLOSED_PRESSURE': None,
                '50Hz_AMPERAGE': None,
                '60Hz_WATTAGE': None,
                '60Hz_AIR_VOLUME': None,
                '60Hz_CLOSED_PRESSURE': None,
                '60Hz_AMPERAGE': None
            }
            previous_date = None
            previous_model = None

            for a in range(len(df)):
                tempdf = df.iloc[[a]]
                current_date = tempdf["DATE"].values[0]
                model_code = tempdf["MODEL CODE"].values[0]
                serial_no = tempdf["SERIAL No."].values[0]
                
                # Update Serial Number display
                self.serial_display.config(text=f"SERIAL No.: {serial_no}")
                
                # Check for model change or new date
                model_changed = (self.current_model is not None and model_code != self.current_model)
                is_new_date = (current_date != self.last_date) if self.last_date is not None else True
                is_new_model_in_day = (model_code != previous_model) if previous_model is not None else False
                
                if model_changed:
                    self.current_model = model_code
                    # Reset all previous values when model changes
                    self.last_good_values = {}
                    self.last_good_serial = None
                
                if is_new_date:
                    self.last_date = current_date
                    previous_model = None  # Reset previous model for new day
                
                current_values = {
                    '50Hz_WATTAGE': tempdf["50Hz WATTAGE"].values[0],
                    '50Hz_AIR_VOLUME': tempdf["50Hz AIR VOLUME"].values[0],
                    '50Hz_CLOSED_PRESSURE': tempdf["50Hz CLOSED PRESSURE"].values[0],
                    '50Hz_AMPERAGE': tempdf["50Hz AMPERAGE"].values[0],
                    '60Hz_WATTAGE': tempdf["60Hz WATTAGE"].values[0],
                    '60Hz_AIR_VOLUME': tempdf["60Hz AIR VOLUME"].values[0],
                    '60Hz_CLOSED_PRESSURE': tempdf["60Hz CLOSED PRESSURE"].values[0],
                    '60Hz_AMPERAGE': tempdf["60Hz AMPERAGE"].values[0]
                }
                
                fluctuations = {}
                ref_serial = "N/A"
                
                if model_changed or is_new_date or not self.last_good_values or is_new_model_in_day:
                    # First run, model change, new date, or new model within same day - set to 5 or 0
                    for key in current_values:
                        fluctuations[key] = 5.00 if current_values[key] != 0 else 0
                    # Mark this as good reference if no fluctuation
                    if all(v == 0 for v in fluctuations.values()):
                        self.last_good_values = current_values.copy()
                        self.last_good_serial = serial_no
                        ref_serial = serial_no
                else:
                    # Compare with last good values
                    for key in current_values:
                        if current_values[key] == 0:
                            fluctuations[key] = 0
                        else:
                            fluctuations[key] = abs(self.last_good_values[key] - current_values[key])
                    ref_serial = self.last_good_serial
                
                # Update reference serial display
                self.ref_serial_display.config(text=f"PREVIOUS REF SN: {ref_serial}")
                
                # Check if current values should become new reference
                if all(v <= 5 for v in fluctuations.values()):
                    self.last_good_values = current_values.copy()
                    self.last_good_serial = serial_no
                
                # Update previous model for next iteration
                previous_model = model_code
                
                dataFrame = {
                    "DATE": current_date,
                    "TIME": tempdf["TIME"].values[0],
                    "MODEL CODE": model_code,
                    "TYPE": tempdf["TYPE"].values[0],
                    "BARCODE": tempdf["BARCODE"].values[0],
                    "SERIAL No.": serial_no,
                    "PASS/NG": tempdf["PASS/NG"].values[0],
                    "50Hz WATTAGE": current_values['50Hz_WATTAGE'],
                    "50Hz WATTAGE FLUCTUATED": fluctuations['50Hz_WATTAGE'],
                    "50Hz AIR VOLUME": current_values['50Hz_AIR_VOLUME'],
                    "50Hz AIR VOLUME FLUCTUATED": fluctuations['50Hz_AIR_VOLUME'],
                    "50Hz CLOSED PRESSURE": current_values['50Hz_CLOSED_PRESSURE'],
                    "50Hz CLOSED PRESSURE FLUCTUATED": fluctuations['50Hz_CLOSED_PRESSURE'],
                    "50Hz AMPERAGE": current_values['50Hz_AMPERAGE'],
                    "50Hz AMPERAGE FLUCTUATED": fluctuations['50Hz_AMPERAGE'],
                    "60Hz WATTAGE": current_values['60Hz_WATTAGE'],
                    "60Hz WATTAGE FLUCTUATED": fluctuations['60Hz_WATTAGE'],
                    "60Hz AIR VOLUME": current_values['60Hz_AIR_VOLUME'],
                    "60Hz AIR VOLUME FLUCTUATED": fluctuations['60Hz_AIR_VOLUME'],
                    "60Hz CLOSED PRESSURE": current_values['60Hz_CLOSED_PRESSURE'],
                    "60Hz CLOSED PRESSURE FLUCTUATED": fluctuations['60Hz_CLOSED_PRESSURE'],
                    "60Hz AMPERAGE": current_values['60Hz_AMPERAGE'],
                    "60Hz AMPERAGE FLUCTUATED": fluctuations['60Hz_AMPERAGE'],
                    "REFERENCE SERIAL": ref_serial
                }
                
                previous_values = current_values.copy()
                previous_date = current_date
                dataList.append(dataFrame)

            # Handle empty dataList case to avoid FutureWarning
            if dataList:
                new_data = pd.DataFrame(dataList)
                # Ensure all columns are present in the new data
                for col in emptyColumn:
                    if col not in new_data.columns:
                        new_data[col] = None
                compiledFrame = pd.concat([compiledFrame, new_data], ignore_index=True)
            
            # output_path = r"\\192.168.2.19\general\INSPECTION-MACHINE\HP2\fluctuatedQC_CSV.csv" # HP2 output path
            # output_path = r"\\192.168.2.19\general\INSPECTION-MACHINE\HP1\fluctuatedQC_CSV.csv"  # HP1 file path
            output_path = r"\\192.168.2.19\ai_team\INDIVIDUAL FOLDER\June-San\p2LTG\p2LTG_TransferData\OTHER PROJECT\fluctuatedQC_CSV.csv" # False Test
            compiledFrame.to_csv(output_path, index=False, encoding='utf-8-sig')
            
            # Update the display
            self.update_display()
            
        except Exception as e:
            print(f"Error processing file: {e}")
    
    def update_display(self):
        """Update both the status box and detailed measurements"""
        try:
            last_row = compiledFrame.iloc[-1]
            has_fluctuation = False
            fluctuation_count = 0
            
            # Check all fluctuation columns
            for column in self.status_vars:
                if column in last_row:
                    value = last_row[column]
                    status = 1 if value > 5 else 0
                    self.status_vars[column].set(f"= {status}")
                    color = "red" if status == 1 else "green"
                    self.status_labels[column].configure(foreground=color)
                    
                    if status == 1:
                        has_fluctuation = True
                        fluctuation_count += 1
            
            # Update the large status box with fluctuation count
            self.update_status_box(has_fluctuation, fluctuation_count)
            
            # Update reference serial display
            if "REFERENCE SERIAL" in last_row:
                ref_serial = last_row["REFERENCE SERIAL"]
                self.ref_serial_display.config(text=f"PREVIOUS REF SN: {ref_serial}")
            
            # Update the graph with current fluctuation values
            self.update_graph(last_row)
            
        except Exception as e:
            print(f"Error updating display: {e}")
    
    def create_section(self, title, columns):
        frame = ttk.Frame(self.details_frame)
        frame.pack(fill=tk.X, pady=5)
        ttk.Label(frame, text=title, font=('Arial', 12, 'bold')).pack(anchor='w')
        for col in columns:
            self.create_status_row(frame, col)
    
    def create_status_row(self, parent, column_name):
        row_frame = ttk.Frame(parent)
        row_frame.pack(fill=tk.X, pady=2)
        
        # Measurement name label
        ttk.Label(row_frame, text=f"{column_name.replace(' FLUCTUATED', '')}:", 
                 width=25, anchor='w').pack(side=tk.LEFT)
        
        # Status value and reset button frame
        status_frame = ttk.Frame(row_frame)
        status_frame.pack(side=tk.LEFT, padx=5)
        
        # Status value
        self.status_vars[column_name] = tk.StringVar()
        self.status_labels[column_name] = ttk.Label(
            status_frame, 
            textvariable=self.status_vars[column_name],
            font=('Arial', 10, 'bold'),
            width=10
        )
        self.status_labels[column_name].pack(side=tk.LEFT)
        
        # Reset button next to the value
        ttk.Button(
            status_frame, 
            text="Reset", 
            width=5,
            command=lambda: self.reset_fluctuation(column_name)
        ).pack(side=tk.LEFT, padx=5)
    
    def reset_fluctuation(self, column_name):
        try:
            # Reset the fluctuation value in the dataframe
            compiledFrame.at[compiledFrame.index[-1], column_name] = 0
            self.status_vars[column_name].set("= 0")
            self.status_labels[column_name].configure(foreground="green")
            
            # Check if we should update the reference values
            last_row = compiledFrame.iloc[-1]
            if all(last_row[col] <= 5 for col in self.status_vars if col in last_row):
                self.last_good_values = {
                    '50Hz_WATTAGE': last_row["50Hz WATTAGE"],
                    '50Hz_AIR_VOLUME': last_row["50Hz AIR VOLUME"],
                    '50Hz_CLOSED_PRESSURE': last_row["50Hz CLOSED PRESSURE"],
                    '50Hz_AMPERAGE': last_row["50Hz AMPERAGE"],
                    '60Hz_WATTAGE': last_row["60Hz WATTAGE"],
                    '60Hz_AIR_VOLUME': last_row["60Hz AIR VOLUME"],
                    '60Hz_CLOSED_PRESSURE': last_row["60Hz CLOSED PRESSURE"],
                    '60Hz_AMPERAGE': last_row["60Hz AMPERAGE"]
                }
                self.last_good_serial = last_row["SERIAL No."]
                self.ref_serial_display.config(text=f"PREVIOUS REF SN: {self.last_good_serial}")
                compiledFrame.at[compiledFrame.index[-1], "REFERENCE SERIAL"] = self.last_good_serial
            
            # Save changes
            compiledFrame.to_csv(output_path, index=False, encoding='utf-8-sig')
            
            # Update the display including the graph and counter
            self.update_display()
        except Exception as e:
            print(f"Error resetting fluctuation: {e}")
    
    def reset_all_fluctuations(self):
        """Reset all fluctuation values to 0"""
        try:
            for column in self.status_vars:
                compiledFrame.at[compiledFrame.index[-1], column] = 0
                self.status_vars[column].set("= 0")
                self.status_labels[column].configure(foreground="green")
            
            # Update reference values since all fluctuations are reset
            last_row = compiledFrame.iloc[-1]
            self.last_good_values = {
                '50Hz_WATTAGE': last_row["50Hz WATTAGE"],
                '50Hz_AIR_VOLUME': last_row["50Hz AIR VOLUME"],
                '50Hz_CLOSED_PRESSURE': last_row["50Hz CLOSED PRESSURE"],
                '50Hz_AMPERAGE': last_row["50Hz AMPERAGE"],
                '60Hz_WATTAGE': last_row["60Hz WATTAGE"],
                '60Hz_AIR_VOLUME': last_row["60Hz AIR VOLUME"],
                '60Hz_CLOSED_PRESSURE': last_row["60Hz CLOSED PRESSURE"],
                '60Hz_AMPERAGE': last_row["60Hz AMPERAGE"]
            }
            self.last_good_serial = last_row["SERIAL No."]
            self.ref_serial_display.config(text=f"PREVIOUS REF SN: {self.last_good_serial}")
            compiledFrame.at[compiledFrame.index[-1], "REFERENCE SERIAL"] = self.last_good_serial
            
            compiledFrame.to_csv(output_path, index=False, encoding='utf-8-sig')
            self.update_status_box(False)  # Set status box to green with 0 count
            self.update_display()  # Update the graph
        except Exception as e:
            print(f"Error resetting all fluctuations: {e}")
    
    def on_closing(self):
        self.observer.stop()
        self.observer.join()
        self.root.destroy()

# Initialize global variables
compiledFrame = pd.DataFrame()
output_path = ""

# Create and run the GUI
root = tk.Tk()
app = FluctuationMonitor(root)
root.protocol("WM_DELETE_WINDOW", app.on_closing)
root.mainloop()
