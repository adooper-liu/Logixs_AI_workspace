; cad-probe.lsp - smoke test for the AutoCAD bridge
; writes one line per test into the bridge result file *CB-RESULT*
(setq f (open *CB-RESULT* "w"))
(write-line (strcat "ACADVER=" (getvar "ACADVER")) f)
(write-line (strcat "DWGNAME=" (getvar "DWGNAME")) f)
(write-line (strcat "ENTLAST-TYPE=" (cdr (assoc 0 (entget (entlast))))) f)
(write-line (strcat "CMDNAMES=" (getvar "CMDNAMES")) f)
(close f)
(princ)
