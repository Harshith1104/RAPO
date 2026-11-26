# Isolation harness conflict: classification B

**B — defective/incompatible audit harness exception semantics; resolved in a new
audit runner.** It is not a candidate7 defect or an unexplained environment issue.

Exact original AX1 assertion and original sealed runner were executed again:
**1 ordinary failure, 53 deselected**. The trace ends with PermissionError:
MISSION_FORBIDS_PROTECTED_WRITE at safe_suite.py line 72. The application writer
uses exclusive create of an already occupied immutable research protocol, and
its unchanged test expects FileExistsError. The audit hook preempts that ordinary
occupied-file error before the OS checks it. The write is rejected in both cases.

The old runner and failing log/XML are preserved. The additive safe_suite_corrected.py
rejects occupied O_CREAT|O_EXCL opens with FileExistsError itself. It permits no
protected write and leaves all other protected opens/mutations blocked. Its new
baseline also protects earlier completion artifacts. The exact correction is in
harness_correction.diff. No production module or original assertion changed.

Corrected-harness regressions: the original AX1 test **passes** and a distinct
protected-file probe **passes**, confirming 'x' raises FileExistsError while 'w',
'a' and 'r+' remain PermissionError and the original bytes remain unchanged.
The broader 1,053/16/7/186 receipt remains historically red and was not rewritten.
