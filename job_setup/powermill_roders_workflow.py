#!/usr/bin/env python3
"""
PowerMill-to-Roders Workflow Automation
========================================
Automatically generates .MAC and .BEF files from .DGK filenames.

INSTRUCTIONS FOR SETUP:
1. Edit the paths in the CONFIGURATION section below
2. Customize the templates if needed
3. Run this script: python powermill_roders_workflow.py
"""

import os
import shutil
from pathlib import Path
from datetime import datetime

# ============================================================================
# CONFIGURATION - EDIT THESE PATHS AT YOUR WORK COMPUTER
# ============================================================================

# Path where PowerMill .DGK files are located (and where .MAC files will be saved)
LOCAL_POWERMILL_PATH =r"F:\Customers" # EDIT THIS

# Path to Roders machine drive (where .BEF files will be copied)
RODERS_DRIVE_PATH = r"\\PCRXP500-901\jobs"  # EDIT THIS (the 500)

# Shared drive on the 800
RODERS_800_DRIVE_PATH = r"\\PCRXP801-162\jobs"

# Optional: If you want to organize .BEF files in a subfolder on Roders drive
RODERS_SUBFOLDER = "Setup_Files"  # Leave empty "" if not needed

# Post processor path (same for every job)
POST_PROCESSOR_PATH = r"C:\dcam\config\ductpost\RXP500_901_long.opt"

# PowerMill project save location
POWERMILL_PROJECT_BASE = r"F:\Milling\Roeders Sessions\Customers"

# Template/workplane setup macro, run straight after the model is imported.
# Set to "" to switch it off.
SETUP_MACRO_PATH = r"C:\DEV\Projects\roeders-automation\job_setup\Main_setup_auto.mac"  # TEST COPY: project copy

# Max characters for the NC program / part name.
# The original RXP500_901.opt cuts the LOADZERO name at 15.
# RXP500_901_long.opt allows 30 - raise this to 30 once that post is tested.
MAX_JOB_NAME_LENGTH = 30

# Working folder for the generated .MAC files (kept out of the customer folders).
# Files here older than CLEANUP_DAYS are deleted automatically each run.
MAC_WORK_PATH = r"C:\PowerMill_Setup_Macros"
CLEANUP_DAYS = 14

# Copy of the newest job macro, always with the same name, so the PowerMill
# button (Run_Job.mac) knows what to run without you finding the file.
LATEST_MAC_NAME = "LATEST_TEST.MAC"  # TEST COPY: never clashes with the live LATEST.MAC

# TEST COPY: put in front of the .BEF FILE NAME only (local file and machine copy).
# The SAVEZERO= name inside the .BEF stays the plain job name.
BEF_FILE_PREFIX = "TEST_"

# TEST COPY: put in front of the job .MAC FILE NAME only, so a test run never
# overwrites a live <job>.MAC. The job name inside the macro stays plain.
MAC_FILE_PREFIX = "TEST_"

# TEST COPY: put in front of the PowerMill PROJECT SAVE name only, so a test run
# never clashes with a saved live project. NC program and part names stay plain.
PROJECT_NAME_PREFIX = "TEST_"

# Desktop path for daily timesheet log
DESKTOP_PATH = os.path.join(os.path.expanduser("~"), "Desktop")

# ============================================================================
# TEMPLATES - CUSTOMIZE THESE FOR YOUR WORKFLOW
# ============================================================================

# .MAC Template (PowerMill macro file)
# {DGK_FULL_PATH}    = full path to the .dgk file e.g. F:\Customers\10596\10596 IT 46.dgk
# {JOB_NAME}         = MAX_JOB_NAME_LENGTH chars max, no spaces e.g. 10596IT46
# {PROJECT_SAVE_PATH} = PowerMill project save location
MAC_TEMPLATE = """IMPORT MODEL FILEOPEN
"{DGK_FULL_PATH}"
CREATE NCPROGRAM ; EDIT NCPROGRAM ; QUIT FORM NCTOOLPATH
RENAME NCPROGRAM "1" "{JOB_NAME}"
EDIT NCPROGRAM "{JOB_NAME}" PARTNAME "{JOB_NAME}"
EDIT NCPROGRAM "{JOB_NAME}" TAPEOPTIONS FILEOPEN
"{POST_PROCESSOR}"
NCTOOLPATH ACCEPT FORM ACCEPT NCTOOLPATHLIST FORM ACCEPT NCTOOLLIST
{SETUP_MACRO_LINE}PROJECT SAVE AS FILESAVE
"{PROJECT_SAVE_PATH}"
"""

# .BEF Template (Roders machine setup file)
BEF_TEMPLATE = """Macoor -all

GETPROBE


SAVEZERO="{JOB_NAME}"




m30
"""

# ============================================================================
# SCRIPT LOGIC - NO NEED TO EDIT BELOW THIS LINE
# ============================================================================

def clear_screen():
    """Clear the console screen."""
    os.system('cls' if os.name == 'nt' else 'clear')


def print_header():
    """Print script header."""
    print("*** TEST COPY ***")
    print("=" * 70)
    print("  PowerMill-to-Roders Workflow Automation")
    print("=" * 70)
    print()


def get_dgk_file():
    """
    Get .DGK file from user input.
    Returns the full path to the .DGK file or None if cancelled.
    """
    # Try to use tkinter file dialog first
    try:
        import tkinter as tk
        from tkinter import filedialog

        root = tk.Tk()
        root.withdraw()  # Hide the main window

        file_path = filedialog.askopenfilename(
            title="Select PowerMill .DGK File",
            initialdir=LOCAL_POWERMILL_PATH,
            filetypes=[("DGK Files", "*.dgk"), ("All Files", "*.*")]
        )

        root.destroy()

        if file_path:
            return file_path
        else:
            print("No file selected.")
            return None

    except ImportError:
        # Fallback to manual input if tkinter not available
        print("File dialog not available. Using manual input.")
        print()
        print(f"Default PowerMill path: {LOCAL_POWERMILL_PATH}")
        print()

        while True:
            filename = input("Enter .DGK filename (with or without extension): ").strip()

            if not filename:
                print("Cancelled by user.")
                return None

            # Add .dgk extension if not present
            if not filename.lower().endswith('.dgk'):
                filename += '.dgk'

            # Check if it's a full path or just a filename
            if os.path.isabs(filename):
                file_path = filename
            else:
                file_path = os.path.join(LOCAL_POWERMILL_PATH, filename)

            # Verify file exists
            if os.path.exists(file_path):
                return file_path
            else:
                print(f"Error: File not found: {file_path}")
                retry = input("Try again? (y/n): ").strip().lower()
                if retry != 'y':
                    return None


def extract_job_name(dgk_path):
    """
    Extract job name from .DGK filename.
    - Removes all spaces
    - Removes special characters that would break PowerMill/Roders
    - Truncates to MAX_JOB_NAME_LENGTH characters (the post cuts longer names)
    """
    job_name = Path(dgk_path).stem

    # Remove leading/trailing whitespace
    job_name = job_name.strip()

    # Remove spaces
    job_name = job_name.replace(" ", "")

    # Remove special characters that could cause issues (keep alphanumeric and underscore/hyphen)
    import re
    job_name = re.sub(r'[^A-Za-z0-9_\-]', '', job_name)

    # Enforce maximum length (set by the post - see MAX_JOB_NAME_LENGTH)
    job_name = job_name[:MAX_JOB_NAME_LENGTH]

    return job_name


def extract_job_number(dgk_path):
    """
    Extract job number (first 5 digits) from .DGK filename.
    E.g. "10596 IT 41 slider.dgk" -> "10596"
    """
    filename = Path(dgk_path).stem
    
    # Extract first 5 digits
    import re
    match = re.match(r'^(\d{5})', filename)
    
    if match:
        return match.group(1)
    else:
        # Fallback: if no 5 digits at start, return None
        return None



def check_mac_exists(mac_path):
    """
    Check if .MAC file already exists and handle user choice.
    Returns: 'proceed', 'skip', or 'cancel'
    """
    if not os.path.exists(mac_path):
        return 'proceed'

    print()
    print(f"WARNING: {os.path.basename(mac_path)} already exists!")
    print()
    print("Options:")
    print("  [S] Skip - Don't generate files")
    print("  [O] Overwrite - Replace existing files")
    print("  [V] View - Show existing .MAC file content")
    print("  [C] Cancel - Exit script")
    print()

    while True:
        choice = input("Your choice (S/O/V/C): ").strip().upper()

        if choice == 'S':
            return 'skip'
        elif choice == 'O':
            return 'proceed'
        elif choice == 'V':
            print("\n" + "=" * 70)
            print(f"Contents of {os.path.basename(mac_path)}:")
            print("=" * 70)
            try:
                with open(mac_path, 'r') as f:
                    print(f.read())
            except Exception as e:
                print(f"Error reading file: {e}")
            print("=" * 70)
            print()
            # Ask again after viewing
            continue
        elif choice == 'C':
            return 'cancel'
        else:
            print("Invalid choice. Please enter S, O, V, or C.")


def generate_mac_file(job_name, dgk_full_path, output_dir, job_number):
    """Generate .MAC file from template."""
    mac_path = os.path.join(output_dir, f"{MAC_FILE_PREFIX}{job_name}.MAC")

    # Create PowerMill project folder if job number exists
    project_save_path = ""
    if job_number:
        project_folder = os.path.join(POWERMILL_PROJECT_BASE, job_number)
        os.makedirs(project_folder, exist_ok=True)
        # Project save path uses forward slashes for PowerMill
        project_save_path = f"{project_folder}\\{PROJECT_NAME_PREFIX}{job_name}".replace("\\", "/")

    # Replace placeholders in template
    # PowerMill uses forward slashes in paths
    dgk_forward_path = dgk_full_path.replace("\\", "/")
    setup_macro_line = f'MACRO "{SETUP_MACRO_PATH}"\n' if SETUP_MACRO_PATH else ""
    content = MAC_TEMPLATE.format(
        DGK_FULL_PATH=dgk_forward_path,
        JOB_NAME=job_name,
        POST_PROCESSOR=POST_PROCESSOR_PATH,
        PROJECT_SAVE_PATH=project_save_path,
        SETUP_MACRO_LINE=setup_macro_line
    )

    with open(mac_path, 'w') as f:
        f.write(content)

    return mac_path


def generate_bef_file(job_name, output_dir):
    """Generate .BEF file from template."""
    bef_path = os.path.join(output_dir, f"{BEF_FILE_PREFIX}{job_name}.BEF")

    # Replace placeholders in template
    content = BEF_TEMPLATE.format(JOB_NAME=job_name)

    with open(bef_path, 'w') as f:
        f.write(content)

    return bef_path


def choose_machines():
    """Ask which machine(s) get the .BEF. Enter on its own = the 500."""
    print("Which machine is this for?")
    print("  [Enter] 500   [8] 800   [B] Both")
    choice = input("Machine: ").strip().upper()
    if choice == '8':
        return [("800", RODERS_800_DRIVE_PATH)]
    if choice == 'B':
        return [("500", RODERS_DRIVE_PATH), ("800", RODERS_800_DRIVE_PATH)]
    return [("500", RODERS_DRIVE_PATH)]


def copy_to_roders(bef_path, job_name, drive_path=None):
    """Copy .BEF file to Roders machine drive."""
    try:
        # Construct destination path
        drive_path = drive_path or RODERS_DRIVE_PATH
        if RODERS_SUBFOLDER:
            dest_dir = os.path.join(drive_path, RODERS_SUBFOLDER)
        else:
            dest_dir = drive_path

        # Create destination directory if it doesn't exist
        os.makedirs(dest_dir, exist_ok=True)

        # Copy file - but don't silently overwrite another job's .BEF
        # (two models can cut down to the same name)
        dest_path = os.path.join(dest_dir, f"{BEF_FILE_PREFIX}{job_name}.BEF")
        if os.path.exists(dest_path):
            print(f"\nWARNING: {BEF_FILE_PREFIX}{job_name}.BEF already exists on the Roders drive.")
            print("It could belong to a different model with the same cut-down name.")
            if input("Overwrite it? (y/n): ").strip().lower() != 'y':
                print("Not copied - Roders file left as it was.")
                return None
        shutil.copy2(bef_path, dest_path)

        return dest_path

    except Exception as e:
        print(f"\nWARNING: Failed to copy .BEF to Roders drive: {e}")
        print("You may need to copy the file manually.")
        return None


def cleanup_old_files(folder, days):
    """Delete .MAC/.BEF files in the working folder older than `days`."""
    cutoff = datetime.now().timestamp() - days * 86400
    removed = 0
    for name in os.listdir(folder):
        if name.upper().endswith(('.MAC', '.BEF')):
            path = os.path.join(folder, name)
            try:
                if os.path.getmtime(path) < cutoff:
                    os.remove(path)
                    removed += 1
            except OSError:
                pass
    return removed


def log_to_timesheet(dgk_full_path):
    """
    Appends a timestamped entry to today's timesheet log on the desktop.
    Creates a new file each day named e.g. Timesheet_17-02-2026.txt
    """
    try:
        now = datetime.now()
        date_str = now.strftime("%d-%m-%Y")
        time_str = now.strftime("%d/%m/%Y %H:%M")

        # Daily log file on desktop
        log_filename = f"Timesheet_{date_str}.txt"
        log_path = os.path.join(DESKTOP_PATH, log_filename)

        # Append entry
        with open(log_path, 'a') as f:
            f.write(f"{time_str} - {dgk_full_path}\n")

        return log_path

    except Exception as e:
        print(f"\nWARNING: Could not write timesheet log: {e}")
        return None


def main():
    """Main workflow execution."""
    clear_screen()
    print_header()

    # Remove the last job's LATEST.MAC so PowerMill can't load an old job
    # if this run is cancelled
    latest_mac = os.path.join(MAC_WORK_PATH, LATEST_MAC_NAME)
    try:
        os.remove(latest_mac)
    except OSError:
        pass

    # Step 1: Get .DGK file
    print("Step 1: Select .DGK file")
    print("-" * 70)
    dgk_path = get_dgk_file()

    if not dgk_path:
        print("\nOperation cancelled.")
        return

    print()
    machines = choose_machines()

    # Extract job name and job number
    original_name = Path(dgk_path).stem
    job_name = extract_job_name(dgk_path)
    job_number = extract_job_number(dgk_path)
    output_dir = MAC_WORK_PATH

    # Create the working folder if needed and clear out old files
    os.makedirs(output_dir, exist_ok=True)
    cleanup_old_files(output_dir, CLEANUP_DAYS)

    print(f"\n✓ Selected: {os.path.basename(dgk_path)}")

    # Show if job name was cleaned/truncated
    if original_name != job_name:
        print(f"✓ Original Name: {original_name}")
        print(f"✓ Job Name (cleaned, max {MAX_JOB_NAME_LENGTH} chars): {job_name}")
        if len(original_name.replace(" ", "")) > MAX_JOB_NAME_LENGTH:
            print(f"  NOTE: Name was truncated to {MAX_JOB_NAME_LENGTH} characters for the post")
    else:
        print(f"✓ Job Name: {job_name}")
    
    if job_number:
        print(f"✓ Job Number: {job_number}")

    print(f"✓ Output Directory: {output_dir}")

    # Step 2: Check for existing .MAC file
    print()
    print("Step 2: Checking for existing files")
    print("-" * 70)

    mac_path = os.path.join(output_dir, f"{MAC_FILE_PREFIX}{job_name}.MAC")
    action = check_mac_exists(mac_path)

    if action == 'cancel':
        print("\nOperation cancelled by user.")
        return
    elif action == 'skip':
        print("\nSkipping file generation (files already exist).")
        return

    # Step 3: Generate files
    print()
    print("Step 3: Generating files")
    print("-" * 70)

    try:
        # Generate .MAC file
        mac_path = generate_mac_file(job_name, dgk_path, output_dir, job_number)
        shutil.copy2(mac_path, os.path.join(output_dir, LATEST_MAC_NAME))
        print(f"✓ Created: {os.path.basename(mac_path)}")
        if job_number:
            print(f"  PowerMill project will save to: F:/Milling/Roeders Sessions/Customers/{job_number}/{PROJECT_NAME_PREFIX}{job_name}")

        # Generate .BEF file
        bef_path = generate_bef_file(job_name, output_dir)
        print(f"✓ Created: {os.path.basename(bef_path)}")

        # Step 4: Copy .BEF to Roders drive
        print()
        print("Step 4: Copying to Roders machine(s)")
        print("-" * 70)

        roders_paths = []
        all_copied = True
        for machine, drive in machines:
            dest = copy_to_roders(bef_path, job_name, drive)
            if dest:
                print(f"✓ Copied to the {machine}: {dest}")
                roders_paths.append(dest)
            else:
                all_copied = False
        if all_copied:
            # The machine(s) have it now - no need for a local copy
            try:
                os.remove(bef_path)
                bef_path = None
            except OSError:
                pass
        else:
            print(f"  Local copy kept for manual copying: {bef_path}")

        # Step 5: Log to timesheet
        print()
        print("Step 5: Logging to timesheet")
        print("-" * 70)

        log_path = log_to_timesheet(dgk_path)
        if log_path:
            print(f"✓ Logged to: {log_path}")

        # Success summary
        print()
        print("=" * 70)
        print("  WORKFLOW COMPLETED SUCCESSFULLY!")
        print("=" * 70)
        print(f"\nGenerated files for job: {job_name}")
        print(f"  • {mac_path}")
        if bef_path:
            print(f"  • {bef_path}")
        for rp in roders_paths:
            print(f"  • {rp}")
        if log_path:
            print(f"  • {log_path}")

    except Exception as e:
        print(f"\nERROR: {e}")
        print("File generation failed.")
        return

    # Wait for user before closing
    print()
    input("Press Enter to exit...")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nOperation cancelled by user (Ctrl+C).")
    except Exception as e:
        print(f"\n\nUNEXPECTED ERROR: {e}")
        input("Press Enter to exit...")
