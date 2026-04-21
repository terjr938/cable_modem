import os
import glob
import csv

def process_logs():
    log_dir = "logs"
    out_dir = "output"
    
    os.makedirs(out_dir, exist_ok=True)
    
    # Define headers with units removed from raw values but added here
    headers = {
        "DSBC": ["RecordID","CurrentTime","Channel","LockedStatus","Modulation","ChannelID","Frequency (Hz)","Power (dBmV)","SNR (dB)","Correctables","Uncorrectables"],
        "DSOFDM": ["RecordID","CurrentTime","Channel","LockedStatus","ProfileID","ChannelID","Frequency (Hz)","Power (dBmV)","SNR/MER (dB)","ActiveSubcarrier","Unerror","Correctable","Uncorrectable"],
        "USBC": ["RecordID","CurrentTime","Channel","LockedStatus","ChannelType","ChannelID","SymbolRate (Ksym/sec)","Frequency (Hz)","Power (dBmV)"],
        "USOFDMA": ["RecordID","CurrentTime","Channel","LockedStatus","ProfileID","ChannelID","Frequency (Hz)","Power (dBmV)"]
    }
    
    data_store = {
        "DSBC": [],
        "DSOFDM": [],
        "USBC": [],
        "USOFDMA": []
    }
    
    uptime_data = [] # Tracker for timestamp and online state
    
    id_counters = {
        "DSBC": 1,
        "DSOFDM": 1,
        "USBC": 1,
        "USOFDMA": 1
    }
    
    files = sorted(glob.glob(os.path.join(log_dir, "*.txt")))
    
    for fpath in files:
        with open(fpath, "r") as f:
            lines = f.readlines()
            
        if not lines: continue
        
        # Determine if file is offline, the script appended time, and the modem Current Time
        offline = False
        current_time = None
        script_time = None
        
        for line in lines:
            if line.startswith("modem_online: "):
                val = line.replace("modem_online: ", "").strip()
                offline = (val == "no")
            if line.startswith("Current Time: "):
                current_time = line.replace("Current Time: ", "").strip()
            if line.startswith("Time: "):
                script_time = line.replace("Time: ", "").strip()
                
        # Record uptime state
        # We'll use script_time as it's guaranteed to be consistently formatted and available even on OFFLINE mode
        if script_time:
            statusnum = 0 if offline else 1
            uptime_data.append([script_time, statusnum])
                
        # Skip parsing tables if offline or current time isn't present
        if offline or not current_time:
            continue
            
        current_section = None
        for line in lines:
            line_str = line.strip()
            
            # Check for section headers
            if line_str == "Downstream Bonded Channels":
                current_section = "DSBC"
                continue
            elif line_str == "Downstream OFDM Channels":
                current_section = "DSOFDM"
                continue
            elif line_str == "Upstream Bonded Channels":
                current_section = "USBC"
                continue
            elif line_str == "Upstream OFDMA Channels":
                current_section = "USOFDMA"
                continue
            elif line_str == "Event Log" or line_str == "":
                current_section = None
                continue
                
            if current_section:
                # skip column header rows in tables
                if "ChannelID" in line_str or "LockedStatus" in line_str:
                    continue
                    
                # Clean up the row for easy splitting
                clean_line = line_str.replace(" Hz", "")
                clean_line = clean_line.replace(" dBmV", "")
                clean_line = clean_line.replace(" dB", "")
                clean_line = clean_line.replace(" Ksym/sec", "")
                
                # Replace known spaced elements to keep them as single columns
                clean_line = clean_line.replace("Not Locked", "Not_Locked")
                clean_line = clean_line.replace(" ,", ",").replace(", ", ",")
                clean_line = clean_line.replace(" ~ ", "~")
                
                parts = clean_line.split()
                if not parts:
                    continue
                    
                record = [id_counters[current_section], current_time] + parts
                data_store[current_section].append(record)
                id_counters[current_section] += 1

    # Write data blocks to CSVs matching templates
    files_map = {
        "DSBC": "DSBC.csv",
        "DSOFDM": "DSOFDM.csv",
        "USBC": "USBC.csv",
        "USOFDMA": "USOFDMA.csv"
    }
    
    for k, rows in data_store.items():
        out_path = os.path.join(out_dir, files_map[k])
        with open(out_path, "w", newline="") as fw:
            writer = csv.writer(fw)
            writer.writerow(headers[k])
            writer.writerows(rows)
            
    # Write the uptime timeline
    uptime_path = os.path.join(out_dir, "uptime.csv")
    with open(uptime_path, "w", newline="") as fw:
        writer = csv.writer(fw)
        writer.writerow(["Timestamp", "Status"])
        writer.writerows(uptime_data)
            
    print(f"Parsing complete. Processed rows:")
    for k in id_counters:
        print(f"  - {k}: {id_counters[k] - 1} records")
    print(f"  - Uptime Events: {len(uptime_data)}")

if __name__ == "__main__":
    process_logs()
