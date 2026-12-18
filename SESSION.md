# SESSION.md – roeders-automation

Update this file at the end of every session. Keep it under 150 lines.

## Last session: 18 Dec 2026

### Done
- Checked the folder structure against CLAUDE.md section 8.
- Made the test copy of the script (`job_setup\powermill_roders_workflow.py`):
  - `LATEST_MAC_NAME = "LATEST_TEST.MAC"`
  - `SETUP_MACRO_PATH` points to `job_setup\Main_setup_auto.mac` in this project.
  - New setting `BEF_FILE_PREFIX = "TEST_"`. The .BEF file name gets `TEST_` in front,
    both the local file and the copy on the machine. `SAVEZERO=` inside stays the plain job name.
  - The script window shows `*** TEST COPY ***` at the top.
- Wrote `job_setup\Run_Test.mac`. It opens the project script and runs `LATEST_TEST.MAC`.
- Added `.gitignore`, `git init`, branch `main`, remote added, first commit. Not pushed.

### Folder check result
- Missing: `job_setup\Load_Job.mac` – not needed (never installed). Section 8 can drop it.
- Missing: `probing\bolsters.xlsx` – new file for module 3. Not made yet.
- `probing\templates\` exists and is empty. That is expected.
- Name differs: `probing\examples\62_62_bolster_setup_ variables b.bef`
  (section 8 says `62_62_bolster_setup__variables_b.bef`). Left as it is.
- Extra: `job_setup\Run_Job.mac` – copy of the live button, used as the pattern for Run_Test.

## Next
1. Mark pushes to GitHub (private repo).
2. Mark adds Run_Test to PowerMill (copy `Run_Test.mac` into `C:\MAC` by hand).
3. Mark tests Run_Test on a real job. Checks from CLAUDE.md section 7, plus:
   - Script window shows `*** TEST COPY ***`.
   - `C:\PowerMill_Setup_Macros\LATEST_TEST.MAC` is written; `LATEST.MAC` is not touched.
   - `TEST_<job>.BEF` lands in `jobs\Setup_Files`; `SAVEZERO=` inside is the plain job name.
4. Only after a good test: start module 3 (probing).

## Open questions
- The job macro `<job>.MAC` in `C:\PowerMill_Setup_Macros` has the same name for test and live.
  A test run overwrites the live `<job>.MAC` for the same job (it asks first).
  Only `LATEST.MAC` matters for Run_Job, so this is probably fine. Confirm.
- A test run deletes `.MAC`/`.BEF` files older than 14 days in `C:\PowerMill_Setup_Macros`,
  the same as the live script. Fine?
- `TEST_` .BEF files stay on the machine drives. Who deletes them after the test?
- Rename the 62-62 example file to match section 8, or update section 8?
