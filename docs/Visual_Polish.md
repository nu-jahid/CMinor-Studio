# Presentation polish (optional UI)

This update does not replace any compiler module, cminorcc, verification script, or recorded test evidence. Restart the local server after installation, then hard-refresh the browser.

- Visual lab: toggle the expandable AST list and connected node diagram. The diagram shows real AST child relationships; hover a node for its full label and source location. Scroll to explore larger trees.
- CFG: choose a function, use minus/plus to zoom and Fit to fit the entire graph. Fullscreen allows more room for reading a fitted graph; Escape returns to the workspace.
- Code workspace: Compare IR selects student IR in the existing side-by-side inspector. Ctrl+Shift+Enter runs; Ctrl+Enter compiles in the editor.
- Testing lab: progress cards read actual local native acceptance summaries and the supplemental release-audit summary. Missing results remain unrecorded. These counts do not represent a percentage of SRS requirements fulfilled.

Validation in the assistant environment: Python compilation and JavaScript syntax checks passed; offline Chromium DOM test with actual compiler analysis responses and the user-supplied test-log summary passed for AST toggle, CFG zoom/fit, IR comparison, test cards and semantic error display. Live browser navigation to localhost was blocked by the environment; native execution and fullscreen should be retested on the student's WSL machine. No fixture or simulated test evidence is shipped in this update.

Review the changes and disclose AI assistance per course requirements. The GUI is optional; retain the original command-line interface and local evidence.
