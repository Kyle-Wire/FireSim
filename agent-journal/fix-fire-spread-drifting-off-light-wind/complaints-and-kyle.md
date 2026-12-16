# Complaints and Kyle notes: Fix fire spread drifting off light wind (FireSim cycle 3)

## 16 Dec 2026
- Kyle (via the coordinator): wind should move forward, fire can move forward. Cycle 3 brief: burnout check, then EXP-022.
- Friction: the cloud container cannot reach LANDFIRE, ScienceBase, IEM or NJ news hosts directly, so the real-fuel read needs THE-COW.
  Saved-run reads went through one short Remote Control session (EXP-023), stopped once it reported.
- Friction: on THE-COW, WSL git cannot read the Windows-made CHI worktree, so `exp.py approve --from-inbox` had to run from Windows Python.
  Worth a tool-bug note in CHI CHANGE-REQUESTS (fixed at once, noted there).
- Cloud run ids (FIRE-NEUTRAL-20261216-0001/-0002) live in a cloud-local SPARC_LIVE_DIR and are not in THE-COW's catalog; the numbers may
  clash with a THE-COW run minted the same day under region-neutral. Copy the manifests in if the catalog must hold them.
- My own miss: EXP-022's "died" line (0.05 km2) sat below the ignition disc (0.071 km2). Fixed in scoring to 0.10 and disclosed; no verdict moved.
