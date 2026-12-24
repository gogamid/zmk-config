# Miryoku migration verification

This branch is for verification only; the working firmware configuration is unchanged.

The workflow checks out the original wrapper at commit 686232375309283f9daf146d1f9a849655069bb0 and builds it with its original Chocofi Kconfig inputs. Both configurations use the native repository's pinned ZMK and one shared west workspace and toolchain per keyboard half. It compares all 360 physical key bindings (including recursively resolved behavior settings and defaults), all Kconfig values, matrix scan properties, and mouse input listeners. The old six unused matrix positions must have no assigned action.

Reports include the two generated devicetrees, Kconfig files, normalized JSON, diffs, frozen dependency revisions and UF2 SHA-256 hashes. The changed physical layout and any scan aliases on nonexistent switches are explicitly reported rather than silently ignored. Binary identity is informational, not the semantic pass criterion.

Run Verify Miryoku migration in GitHub Actions on this branch. Download miryoku-comparison-left and miryoku-comparison-right. A pass establishes equivalence within the tested scope, not identical firmware bytes, timing under all possible event sequences, or behavior of the historical November binary built against an unpinned revision. Test the actual keyboard before adopting the firmware.
