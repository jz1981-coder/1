# Phase102 CI recheck

The first Phase102 CI pass exposed two test/contract issues and they have been corrected:
1. The hypothesis fixture had registration/revision arguments shifted, so the Engine identity guard correctly rejected it. The fixture now uses the Engine's actual registration/revision tuple.
2. Knife accepted an empty candidate-view row set as structurally valid even though no candidate could be reasoned about. The candidate-view gate now requires 1–5 rows; the regression assertion checks this explicit rejection.

The recheck must run against the current branch head. Until it completes successfully, Phase102 remains verification-pending.
