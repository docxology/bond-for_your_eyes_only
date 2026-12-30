# Results

The mission was executed end to end through the frozen protocol; all results
below are computed live by the domain modules (never hand-authored).

| Stage | Result |
|---|---|
| Escrow release | quorum 2-of-3 · key 2185628714235507769 · fingerprint match True · custody True (3-record chain) |
| Erasure-coded recovery | 4-of-6 · recovered match True |
| Underwater retrieval | 42 m · 600 s bottom · 14 decompression stops · 3580.722 s total · surface offset (-143.229, 71.614) m · reachable True |
| Island routing | corfu -> paxi -> lefkada -> ithaca -> wreck_site · 4 hops · 56.00 nm · cost 57.000 |
| Fire control | feasible True · intercept 94.6 s · lead 9.89° · closest-approach 0.0 m |
| Acoustic link | SNR 52.33 dB at 3500 m · TL 44.06 dB · threshold 8 dB · margin 44.33 dB · max range 18553 m · closes True |

## Escrow release

A quorum of 2 of 3 custodians
releases the key deterministically. The reconstructed key is
2185628714235507769, confirmed to match the escrow fingerprint
(True). A smaller quorum is rejected, and a tampered
share fails verification before release.

Custody is an audited concern here, not decoration: the escrow carries a
3-record SHA-256 hash-chained ledger of the handoffs, whose
well-formedness is recomputed (True) and whose tip hash is
6caf9ee7a9d5cc3dd790725b384fcfc85be569dd89eae5890441c34bc6160980.

That confirmation is *re-derived*, not asserted: the domain-separated SHA-256
fingerprint of the released key is recomputed and compared against the one the
escrow stored. This
matters because the preflight check treats the same value as a pass/fail
verdict — had it been a stapled literal, the verdict could never have failed
and would have reported success regardless of what release returned.

## Erasure-coded key recovery

The released key is encoded as 4 data symbols
into 6 code fragments over GF(p). Any
4 fragments recover the key (recovered matches
original: True), and a corrupted fragment is detected by
the integrity checksum before it can yield a wrong key.

The any-`k` claim is tested as stated rather than in its easy form: the decoder
takes an explicit set of surviving fragment positions, and the test suite
enumerates *every* combination of surviving fragments — including sets that
contain none of the leading ones — and requires each to reconstruct the key.
Requesting checksum verification when no checksum symbol is present is an
error rather than a silent skip, so a caller asking to be protected is never
told that nothing was wrong.

## Underwater retrieval

The retrieval dive to 42 m completes in
3580.722 s of deterministic profile time: a
600 s bottom exposure followed by
14 decompression stops totaling 2841 s
of ascent, each stop sized from the compartment ceilings (see §2). The surface
drift offset is (-143.229, 71.614) m;
the target is reachable within the operational envelope
(True). The depth-time profile is shown in
Figure [@fig:dive_profile].

![ATAC underwater retrieval dive profile](../../../output/figures/dive_profile.png){#fig:dive_profile}

## Island insertion routing

The least-cost insertion route from the staging base to the wreck site is
corfu -> paxi -> lefkada -> ithaca -> wreck_site (4 hops, 56.00 nm,
cost 57.000). The route cost blends distance and risk, but on
this graph that blend never changes the answer: for all 28 node pairs the route
chosen at risk weight 0 is the route chosen at risk weight 50, because the
Ionian island chain's safest corridor is also its shortest. The reported route
is therefore the shortest route, and this section claims nothing more for it.
The risk term is exercised as a mechanism on a purpose-built two-option graph
in the test suite, not here. The Ionian graph and planned route are shown in
Figure [@fig:island_graph].

![ATAC Ionian insertion route](../../../output/figures/island_graph.png){#fig:island_graph}

## Targeting solution

The ATAC fire-control solution for the canonical contact is feasible
(True) with an intercept time of 94.6
s, a lead angle of 9.89° and a weapon course of
54.89°; where a close is not achievable, the module
reports the closest-approach distance (0.0 m). The
intercept geometry is shown in Figure [@fig:targeting_geometry].

![ATAC targeting intercept geometry](../../../output/figures/targeting_geometry.png){#fig:targeting_geometry}

## Acoustic link budget

At the 3500-m operating range the ATAC uplink receives
52.33 dB (path loss 44.06 dB) against a
8 dB detection threshold, leaving a margin of
44.33 dB; the link closes (True) with a
maximum acoustic range of 18553 m. Because the operating
range sits inside that maximum, the uplink is not run at the edge of its
budget. The SNR-vs-range curve is shown in Figure [@fig:acoustic_link].

![ATAC underwater acoustic link budget](../../../output/figures/acoustic_link.png){#fig:acoustic_link}
