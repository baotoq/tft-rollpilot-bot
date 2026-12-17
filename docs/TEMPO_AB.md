# Arena v2 · Tempo reserve experiment 01

Preregistered against RC4 `936702ad43a2228e8a6fa49e8a14052e5a928b67`.
This is a fictional, local simulation, not TFT performance or live advice.

* **Intervention:** only Pilot's Tempo reserve floor can change. At the start
  of rounds 2–6 inclusive, with at most 45 of 75 HP, cap the floor at 1 or 0
  shards instead of the usual 2. Existing pressure logic (HP ≤30 or at least
  two consecutive losses) already zeroes it; never raise it. Change no other
  decisions, RNG keys, unit values, opponents, scoring or rules.
* **Development:** run unmodified Tempo and both floor settings against the
  same seven rivals on all 150 seeds **440000–440149**, inclusive. Select one
  floor by most wins, then fewest early KOs, then most top-four results,
  then lowest summed place, then prefer the smaller intervention (floor 1).
  This is a screen, not an estimate of out-of-sample performance.
* **Freeze** the selected floor before opening the fresh **940000–940099**
  window. Score exactly one control and one selected-candidate match per
  seed; no post-selection tuning, retries, filtering or additional variants.
  Neither RC3 nor RC4 evaluation seeds participate. Reruns verify artifacts
  only. Use a new protocol and a disjoint window for future changes.
* **Decision:** retain the candidate for further offline study only if, across
  all 100 paired seeds, it places first more often AND is eliminated by the
  end of round 6 no more often. Otherwise keep the control. Report top-four
  count and mean finish as secondary outcomes; neither overrides this gate.
  The original replay commands stay fixed regardless.
* **Uncertainty:** report exact paired counts of first places gained and lost,
  and a two-sided exact paired sign test on those discordant seeds. Do not
  mistake an observed gate pass for a validated, generalizable improvement.
  Give descriptive 95% Wilson intervals for binary rates per arm. Shared
  event keys do not prevent roster, opponents or outcomes from diverging.
