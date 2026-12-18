# roeders-automation – PowerMill / Röders job automation brief

Last updated: 18 Dec 2026
Owner: Mark (CAM programmer, MTool, Oldham)

Use this brief to continue the work in a new chat, or save it as `CLAUDE.md`
in the project folder so Claude Code reads it at every start.
Sections 8–10 cover the project setup and the next module.

---

## 1. The setup

- **CAM software:** PowerMILL Pro **2012 R2** (64-bit). In this chat we call it "PowerMill 12".
- **Machines:** two Röders machines.
  - **500:** shared drive `\\PCRXP500-901\jobs`
  - **800 (an 801):** shared drive `\\PCRXP801-162\jobs`
- **Post:** DuctPost option file `C:\dcam\config\ductpost\RXP500_901.opt`. There is no support for this post now.
- **Models:** `.dgk` files in `F:\Customers\<job number>\`
- **Projects:** saved to `F:\Milling\Roeders Sessions\Customers\<job number>\<job name>`
- **Templates:** `C:\Roeders_HighSpeed_Templates\RPX500_901\misc\Main_setup.ptf`.
  This file holds the folders `top_surface` and `Bottom_surface ` (with a space at the end).
- **Workplanes:** the design office supplies them in each model, at the centre and top of the block.
  Names change from job to job, for example `item 7 top` and `item 7 bottom`.
- **PowerMill macros folder:** `C:\MAC` (shows under Macros in the Explorer tree).
- **Windows user:** `C:\Users\Powermill\`

---

## 2. Mark's manual process (before automation)

1. Find the model for the job. (A script opens the job folder.)
2. Import the model.
3. Activate the workplane for the side to machine.
4. Make a block from the model. On the **top**, add **+1mm** on Z max and lock it,
   because the part is only roughed and has stock on top.
   The **bottom** gets no extra, so the cutter does not cut into the feet.
   When you activate the bottom workplane, the block stays where it is. So **one block covers both sides.**
5. Import the template toolpaths.
6. Choose the boundaries, then calculate and trim. **This stays manual.**
   There are too many variables and about 150 template toolpaths.
7. Do the same for the bottom.
8. Calculate with **batch processing**. The active NC program collects the toolpaths automatically.

---

## 3. What is automated now (working and tested)

From one click in PowerMill:

1. **Double-click `Run_Job`** in the Macros tree. This opens the Python script.
2. **In the script window:**
   - Pick the `.dgk` model.
   - Pick the machine: **Enter = 500**, **8 = 800**, **B = both**.
3. The script does the rest:
   - Makes the job name from the file name: spaces removed, maximum **30** characters.
   - Writes the job `.MAC` and a fixed-name copy, `LATEST.MAC`, to `C:\PowerMill_Setup_Macros\`.
   - Writes the `.BEF` and copies it to the chosen machine(s), into `jobs\Setup_Files`.
     It asks before it overwrites an existing `.BEF`.
     It deletes the local `.BEF` after a successful copy, and keeps it if the copy fails.
   - Writes a timesheet line to `Desktop\Timesheet_DD-MM-YYYY.txt`.
   - Deletes `.MAC`/`.BEF` files older than 14 days in the working folder.
   - Writes **nothing** into the customer folders now.
4. **Click OK** on the PowerMill message when the script says COMPLETED.
5. PowerMill runs `LATEST.MAC`, which does this:
   - Imports the model.
   - Creates the NC program, with name = part name = job name and post = `RXP500_901_long.opt`.
   - Runs `Main_setup_auto.mac`:
     - It stops if a toolpath `REF` exists, so the template does not load twice.
     - It imports the template.
     - It finds the workplane with "top" in its name and the one with "bot" in its name (upper or lower case).
       If it does not find one, it asks you to type the name.
     - It makes the block on the top workplane: reset, Z max = 1.0, locked.
     - It sets all toolpaths in `top_surface` to the top workplane, and all in `Bottom_surface ` to the bottom one (REAPPLYFROMGUI).
     - It leaves the top workplane active.
   - Saves the project.

### Post fix (tested on the machine)
- The original post cut the part name (`LOADZERO="..."`) at **15 characters**.
  The cause was `field width = 15` in `define format ( ID )`.
- `RXP500_901_long.opt` changes only that line to **30**, plus a dated comment line.
  Mark tested it and it works.
- The old 9-character limit in the script was never needed.

---

## 4. Files (current versions)

| File | Location on the PowerMill PC | Purpose |
|---|---|---|
| `powermill_roders_workflow.py` | `C:\Users\Powermill\Desktop\Script\` | Main job script (Python) |
| `Run_Job.mac` | `C:\MAC\` | One-button start |
| `Load_Job.mac` | `C:\MAC\` | Fallback: run `LATEST.MAC` by hand |
| `Main_setup_auto.mac` | `C:\Roeders_HighSpeed_Templates\RPX500_901\misc\` | Template, workplanes and block |
| `RXP500_901_long.opt` | `C:\dcam\config\ductpost\` | Post with 30-character part name |
| `RXP500_901.opt` | `C:\dcam\config\ductpost\` | Original post. Keep it as a fallback. |
| `test_powermill_link.vbs` | anywhere | Test for remote control (see 6) |

### Main settings at the top of the Python script
```
LOCAL_POWERMILL_PATH  = r"F:\Customers"
RODERS_DRIVE_PATH     = r"\\PCRXP500-901\jobs"
RODERS_800_DRIVE_PATH = r"\\PCRXP801-162\jobs"
RODERS_SUBFOLDER      = "Setup_Files"
POST_PROCESSOR_PATH   = r"C:\dcam\config\ductpost\RXP500_901_long.opt"
POWERMILL_PROJECT_BASE= r"F:\Milling\Roeders Sessions\Customers"
SETUP_MACRO_PATH      = r"C:\Roeders_HighSpeed_Templates\RPX500_901\misc\Main_setup_auto.mac"
MAX_JOB_NAME_LENGTH   = 30
MAC_WORK_PATH         = r"C:\PowerMill_Setup_Macros"
CLEANUP_DAYS          = 14
LATEST_MAC_NAME       = "LATEST.MAC"
```

### Run_Job.mac
```
OLE FILEACTION 'open' 'C:\Users\Powermill\Desktop\Script\powermill_roders_workflow.py'
MESSAGE INFO "Pick the model and machine in the script window. When it says COMPLETED, click OK here."
MACRO "C:\PowerMill_Setup_Macros\LATEST.MAC"
```

### Main_setup_auto.mac
```
IF entity_exists('toolpath', 'REF') {
	MESSAGE WARN "Template already loaded - REF toolpath exists. Macro stopped."
	MACRO ABORT
}
IMPORT TEMPLATE PROJECT FILEOPEN
"C:\Roeders_HighSpeed_Templates\RPX500_901\misc\Main_setup.ptf"

STRING top = ""
STRING bot = ""
FOREACH wp IN folder('Workplane') {
	IF position(lcase($wp.Name), 'top') >= 0 { $top = $wp.Name }
	IF position(lcase($wp.Name), 'bot') >= 0 { $bot = $wp.Name }
}
IF $top == "" { $top = INPUT "No workplane with TOP in its name - type the top workplane name" }
IF $bot == "" { $bot = INPUT "No workplane with BOTTOM in its name - type the bottom workplane name" }

FORM BLOCK
EDIT BLOCK ZMAX UNLOCK
ACTIVATE WORKPLANE $top
EDIT BLOCK RESET
EDIT BLOCK ZMAX "1.0"
EDIT BLOCK ZMAX LOCK
BLOCK ACCEPT

FOREACH tp IN folder('Toolpath\top_surface') {
	ACTIVATE TOOLPATH $tp.Name
	FORM TOOLPATH
	EDIT TPPAGE WORKPLANE
	ACTIVATE WORKPLANE $top
	EDIT TOOLPATH $tp.Name REAPPLYFROMGUI
}
FOREACH tp IN folder('Toolpath\Bottom_surface ') {
	ACTIVATE TOOLPATH $tp.Name
	FORM TOOLPATH
	EDIT TPPAGE WORKPLANE
	ACTIVATE WORKPLANE $bot
	EDIT TOOLPATH $tp.Name REAPPLYFROMGUI
}
ACTIVATE WORKPLANE $top
```

---

## 5. PowerMill 2012 R2 macro facts (learned by testing)

**Works:**
- `FOREACH ... IN folder('...')`
- `position()` and `lcase()`
- `$tp.Name`, `$wp.Name`
- `IMPORT TEMPLATE PROJECT`
- `OLE FILEACTION 'open' '<file>'` (it opens the .py and runs it)
- `MESSAGE INFO` (it waits for OK)
- `MACRO "<path>"` (it runs another macro)
- Block commands: `FORM BLOCK`, `EDIT BLOCK ZMAX ...`, `BLOCK ACCEPT`

**Does not work:**
- `INPUT ENTITY WORKPLANE "..."` gives "Cannot evaluate expression".
- `MACRO PAUSE "..."` gives "Unsupported feature or command".

**Not tested yet:** `entity_exists()` (the REF guard), `MESSAGE WARN`, `MACRO ABORT`, plain `INPUT "..."`.

**Watch for:**
- Each template import in the same session adds `_1`, `_2` to the names. The REF guard is there to stop this.
- The safe way to get unknown PM12 commands is to **record a macro** (Macros → Record), then edit it.

---

## 6. Open items and ideas

1. **Second model in the same session (moving half + fixed half).**
   Mark's manual steps for the second model, e.g. item 6 fixed half after item 7 moving half:
   1. Import the model. It lands on top of the first, because the first model's workplane is active.
   2. Transform the model: rotate **Y 180**.
   3. Move it clear, e.g. **X +500**. Any amount is fine if the models do not overlap.
   4. Make a block around it with **0** expansion.
   5. Create a workplane at the **block centre, top**. Name it, e.g. `item 6 top`.
      Ignore the workplane that came in with the model.
   6. Make the block with +1mm on top.
   7. Import the templates and put them on the new workplane.
   8. Rename the folders `mh_` / `fh_` (moving half / fixed half). Today he does this by hand.

   **Blockers in the current macros:**
   - The REF guard stops the second template import.
   - Two workplanes contain "top".
   - The folder names repeat.

   **Next step:** Mark records steps 1–8 once in PM12 and sends the .mac.

   **Questions to answer:**
   - Does the second model also need a bottom workplane?
   - Is it always Y180 / X+500?
   - How do we choose `mh_` / `fh_`? Proposal: the script asks "M or F".

2. **Toolbar button for Run_Job.**
   PM12 has toolbars "Customise 1–5". The way to add a macro button is not known yet.
   Next step: Mark sends a screenshot of the right-click menu on an empty Customise toolbar.

3. **Run a macro on a timer / from outside PowerMill.**
   - Way A: start PowerMill with the `-macro <file>` switch from Windows Task Scheduler.
     This opens a new PowerMill. It is not confirmed for 2012 R2.
   - Way B: send commands to the open PowerMill through COM (`PowerMILL.Application`).
   - **Test:** `test_powermill_link.vbs`. Open PowerMill, then double-click the file.
     It shows "Link test OK" if Way B works. **No result yet.**
   - Limit: a timer cannot pick the model or the machine. Use it only for jobs that need no choices, e.g. an overnight batch.

4. **Ideas that are parked:**
   - Template choice by job type in the script.
   - A macro that deletes uncalculated toolpaths after the batch.
   - "Finish job" macro: batch → delete unused toolpaths → write NC.
     Mark said batch processing plus the active NC program already does most of this.

---

## 7. Things to check after any change

- Run one job of each type end to end.
- Open 2–3 toolpaths. Check that each is on the correct workplane.
- Open the Block form. Check that Z max = 1.0, it is locked, and it is on the top workplane.
- Open the tape. Check that `LOADZERO="..."` shows the full name.
- On the machine, check that the `.BEF` `SAVEZERO` name and the tape `LOADZERO` name match, and that the zero loads.
- Run Run_Job a second time in the same session. You must get the "already loaded" warning and no `REF_1` toolpaths.

---

## 8. Project setup on the works PC (Claude Code + VS Code)

**Project name:** `roeders-automation` (no umlaut).
**Location:** `C:\DEV\Projects\roeders-automation` (Mark gives the exact path).

### Golden rule: the live setup is never touched
The daily setup works. Claude Code must **never** edit, move or delete these:
- `C:\Users\Powermill\Desktop\Script\` (the live Python script)
- `C:\MAC\Run_Job.mac`, `C:\MAC\Load_Job.mac`
- `C:\Roeders_HighSpeed_Templates\RPX500_901\misc\Main_setup_auto.mac`
- `C:\dcam\config\ductpost\` (all posts)
- `C:\PowerMill_Setup_Macros\LATEST.MAC`

Claude Code works **only** inside the project folder.
Mark copies a change to the live location himself, after he tests it on a real job.

### Folder structure
```
roeders-automation\
  CLAUDE.md                     <- this brief
  job_setup\
    powermill_roders_workflow.py   <- copy of the desktop script (start point)
    Main_setup_auto.mac            <- copy
    Run_Test.mac                   <- new: test button (see below)
    Load_Job.mac                   <- copy
  post\
    RXP500_901_long.opt            <- copy (reference only)
  probing\
    examples\block_pickup.bef      <- Mark's example (raw block)
    examples\62_62_bolster_setup__variables_b.bef  <- Mark's example (two bores)
    templates\                    <- new .BEF templates (module 3)
    bolsters.xlsx                  <- new bolster database (module 3)
```
Put the folder in a **private** GitHub repo, so a bad change can be rolled back.

### Test mode (the test copy runs beside the live copy)
- In PowerMill, a **Run_Test** button sits next to Run_Job. Run_Test points to the **project** copy of the script.
- If a test fails, Mark uses Run_Job (the live copy) as normal.
- When the test copy is proven, it replaces the live copy. Then Run_Test can be removed.
- The test script must differ from the live script only in these settings:
  - It writes `LATEST_TEST.MAC`, **not** `LATEST.MAC`, so the two never clash.
  - `SETUP_MACRO_PATH` points to the **project** copy of `Main_setup_auto.mac`.
  - The .BEF still goes to the real machine (500 / 801). Mark wants this.
    The **file name** gets `TEST_` in front, e.g. `TEST_11114IT6fhdieissAJR.BEF`.
    The `SAVEZERO=` name inside stays the plain job name.
- `Run_Test.mac`:
```
OLE FILEACTION 'open' '<project>\job_setup\powermill_roders_workflow.py'
MESSAGE INFO "TEST COPY - pick the model and machine. When it says COMPLETED, click OK here."
MACRO "C:\PowerMill_Setup_Macros\LATEST_TEST.MAC"
```

### Modules (one at a time)
1. **Job setup:** Python script + PowerMill macros. Working now.
2. **Post:** RXP500_901_long.opt. Done.
3. **Probing:** .BEF templates + bolster database. **Next module.**

Later, not now: PowerInspect (old version), Herco roughing side, workshop dashboard.

Work method: keep each session to **one small task** that ends in a tested result.

---

## 9. Module 3 – Probing (.BEF) notes so far

### Goal
The script writes a .BEF that probes the job and sets the zero by itself.
Today the .BEF only does `Macoor -all`, `GETPROBE`, `SAVEZERO=<job>`, `m30`,
and Mark picks up the job by hand at the machine with the "automatic Set up" screen.

### RMS6 cycle commands seen in Mark's files
| Command | Use |
|---|---|
| `Macoor -all` | Reset coordinates |
| `getprobe` / `putprobe` | Load / put away the probe |
| `LOADZERO=<name>` | Load a saved zero (start reference) |
| `SLINE -A=Y -Y=.. -s1=x..;y..;z.. -s2=..` | Two touches on a face: squares the job (= "Edge") |
| `SPOINT -A=-Z -Z=0 -s1=x..;y..;z..` | One touch on top: sets Z0 |
| `SCBLOCK -A=X -X=0 -Y=0 -W=<width X> -D=<width Y> -s1=..` | Raw block: centre in X/Y |
| `SDRILLTURN -Ang=0 -S1=.. -S2=..` | Two bores: squares the job |
| `SDRILLCENTER -TX=.. -TY=.. -S1=.. -S2=..` | Centre between two bores |
| `SAVEZERO=<name>` | Save the zero |
| `VAR $name = value` | Variables, with arithmetic |
| `XCALL <file>.bef` | Call another .bef (used in the post) |

Source of truth for syntax: Mark's NotebookLM with the full Röders RMS catalogue.
Check every new command there before use.

### Mark's method
- **Raw block:** first Edge (SLINE) to square the job, then Raw block (SCBLOCK).
- **Bolster with bores (e.g. 62-62):** SDRILLTURN on two bores to square, then SDRILLCENTER.
- The Röders control can track the job angle, so squaring by probe is enough.

### Decisions so far
- **Fix in block_pickup.bef:** `$SideProbe_Z = $ApproxZ_Top - 25.0` probes 25mm down. That is too near the bed.
  Use **-5** (5mm below the top), and make it a setting. The clearance comment says 3mm but the value is +5; check which one is wanted.
- **Check with NotebookLM:** are `-s1/-s2` in SLINE start points or touch points?
  In the example they sit exactly on the face (`y$FrontFaceY`), with no clearance.
- **Z reference:** probe each pallet once and save a fixed zero (e.g. `PALLET_500`, `PALLET_801`), Z on the pallet face.
  Every .BEF starts with `LOADZERO=` that pallet zero.
  Approx. Z top = pallet + vice/parallels height (same vices and parallels in general) + block height from PowerMill.
- **Block widths:** PowerMill knows the block size. Two options, not decided yet:
  (a) the script asks Mark to type width X/Y; (b) the PowerMill macro writes the .BEF after it makes the block
  (needs a test: can PM12 macros write text files?).
- **Bolster database:** a deterministic lookup, no AI at run time.
  The script asks for the bolster code. If the code is in the sheet, it fills the .BEF.
  If it is new, Mark types the sizes and bore centres once, and the script saves them.
  Columns (draft): code, maker (Hasco / Meusburger), half (moving / fixed), size X, Y, Z,
  bore 1 X/Y, bore 2 X/Y, bore depth, machine limit (500 / 801).
  Gemini may help fill rows, but **check every row against the maker's drawing**. A wrong bore centre sends the probe into the plate.
- The 500 pallet limits the largest bolster. The 801 takes bigger ones.

### Open questions
- Is the vice always in the same place on the pallet? If so, store one start XY per vice.
- Are the 62-62 bore positions (±124, −99) and depth (65) the same for every 62-62 die?
- Same RMS6 version on the 500 and the 801?

---

## 10. First task for Claude Code

1. Create the folder structure in section 8 inside `roeders-automation`.
2. Mark copies these in by hand (Claude Code must not fetch them from the live locations):
   the desktop script, `Main_setup_auto.mac`, `Load_Job.mac`, `RXP500_901_long.opt`, and the two example .BEF files.
3. Make the test changes in the project copy of the script only:
   `LATEST_TEST.MAC`, project `SETUP_MACRO_PATH`, and the `TEST_` file name prefix on the .BEF.
4. Write `Run_Test.mac`.
5. Set up the private GitHub repo and make the first commit.
6. Stop. Mark tests Run_Test on a real job before any probing work starts.
