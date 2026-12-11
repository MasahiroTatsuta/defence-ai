"""L2 arm constants: one striker (S1a), incoming-track retargeting (P1) with two assignees per track (D2), the striker ammunition reserve (W1), the support altitude hold off (N1 stopped), the support ammunition reserve (W2), the support closing-speed fire discipline (Q1) and one armed support kept 40 km ahead of the own escort (L1) only from the elapsed time GUARD_AFTER_S seconds (L2). E2: target 0 on an escort track farther than 30 km (3D), at any altitude (the E1 step with a 30 km limit). EVF: while the own MWS is active, recompute the evasion direction every control call (1 s) from the current own MWS tracks. PD: a support fighter turns directly away from the estimated target of its latest own missile for 15 s after the launch, unless another rule set the turn or the own MWS is active. RC: every fighter caps its shot threshold (the RNorm limit) at 0.3 while its final target is a track below 8,000 m that is not identified as the enemy escort. HG: when a fast high non-escort track and two low tracks have both been seen by 300 s, the guard station runs before 630 s and the guard holds 12,000 m. HR: once the raid trigger of this fighter has fired by 240 s, the intervening striker holds 12,000 m (the S3(a) rule) and every fighter at 10,000 m or above may target the enemy escort track up to 60 km (else the E2 30 km)."""
STRIKERS = 1
INCOMING_RETARGET = True
AMMO_RESERVE = True
DUAL_ENGAGE = True
SUPPORT_ALTITUDE_HOLD = False
SUPPORT_AMMO_RESERVE = True
SUPPORT_CLOSING_DISCIPLINE = True
GUARD_STATION = True
GUARD_AFTER_S = 630.0
ESCORT_RANGE_HOLD = True
ESCORT_RANGE_M = 30000.0
EVASION_FAST = True
POST_LAUNCH_DRAG = True
SHOT_RANGE_CAP = True
RAID_GUARD = True
RAID_STRIKER = True
RAID_STRIKER_DEADLINE_S = 240.0
