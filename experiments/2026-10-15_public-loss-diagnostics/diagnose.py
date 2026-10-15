"""保存済みPublicログの読取り診断。方策・シミュレータはimportしない。"""
import csv
import hashlib
import itertools
import json
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
RECOVERY = OUT.parent / "2026-10-15_public-batch-2100-recovery"
ZIP_SHA = "7783eb6d5c4837c7b274515113f8ef78050accb5fe654ff433445d87428e40e5"


def read(path):
    return json.loads(path.read_bytes())


def result_counts(matches):
    counter = Counter(match["result"] for match in matches)
    return dict(win=counter["Win"], loss=counter["Lose"], draw=counter["Draw"], nocontest=0)


def scope_check(data):
    header, matches = data[0], data[1:]
    n = sum(header["record"].values())
    subsets = [subset for subset in itertools.combinations(range(len(matches)), n)
               if result_counts([matches[index] for index in subset]) == header["record"]]
    observed = result_counts(matches)
    return dict(header_record=header["record"], detail_record=observed,
                detail_count=len(matches), header_total=n,
                same_count_subset_matches=len(subsets),
                cumulative_including_all_details_possible=all(header["record"][key] >= value for key, value in observed.items()),
                cause="unconfirmed: server aggregation scope/update timing not exposed")


def main():
    baseline = read(RECOVERY / "verification.json")
    datasets, source_hashes = {}, {}
    for agent, metadata in baseline["agents"].items():
        path = RECOVERY / metadata["raw_path"]
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert digest == metadata["raw_sha256"]
        datasets[agent] = read(path)
        source_hashes[agent] = digest
    archive_path = ROOT / "submissions/h4_20261013_candidate.zip"
    assert hashlib.sha256(archive_path.read_bytes()).hexdigest() == ZIP_SHA
    with zipfile.ZipFile(archive_path) as archive:
        args = json.loads(archive.read("args.json"))
        config = json.loads(archive.read("config.json"))
        source_files = {name: hashlib.sha256(archive.read(name)).hexdigest() for name in archive.namelist()}
    assert args["numAttackers"] == 4

    def gate(track, limit):
        return track[0] > .5 and int(track[4]) > 0 and track[5] <= args["shotThreshold"] and track[2] <= limit

    aircraft, match_rows, timelines = [], [], []
    decisions = mismatches = 0
    for number, match in enumerate(datasets["H4"][1:], 1):
        logs = match["detail"]["logs"]
        times = [frame["ptime"] for frame in logs["observations"]]
        assert times == [frame["ptime"] for frame in logs["actions"]] == [frame["ptime"] for frame in logs["infos"]]
        assert times == sorted(set(times))
        groups = defaultdict(list)
        for obs, actions in zip(logs["observations"], logs["actions"]):
            assert set(obs["data"]) == set(actions["data"])
            for port, value in obs["data"].items():
                action = actions["data"][port]
                index = int(value["own"][8])
                assert index in (1, 2, 3, 4) and value["own"][3] > 0
                target = 0
                if value["threat"][0] < .5:
                    if gate(value["escorted"], args["fireRangeEscortedKm"]):
                        target = int(value["escorted"][4])
                    elif gate(value["enemy"], args["fireRangeFighterKm"]):
                        target = int(value["enemy"][4])
                decisions += 1
                mismatches += target != action["target"]
                for field, table in (("turn", "turnTable"), ("speed", "speedTable"), ("alt", "altTable")):
                    assert isinstance(action[field], int) and 0 <= action[field] < len(config[table])
                groups[index].append((obs["ptime"], value, action))
        per_match = []
        for index, series in sorted(groups.items()):
            decreases = []
            for previous, current in zip(series, series[1:]):
                before, after = previous[1]["own"][9], current[1]["own"][9]
                assert after <= before
                if after < before:
                    assert current[0] - previous[0] == config["interval"]["step"]
                    requested = previous[2]["target"]
                    decreases.append(dict(previous_time=previous[0], observed_time=current[0], amount=before-after,
                        previous_request_type="estimated_escort" if requested > 0 and requested == int(previous[1]["escorted"][4]) else "other_or_unidentified"))
            escort_ready = [frame for frame in series if gate(frame[1]["escorted"], args["fireRangeEscortedKm"]) and frame[1]["own"][9] > 0 and frame[1]["threat"][0] < .5]
            range_blocked = [frame for frame in series if frame[1]["escorted"][0] > .5 and frame[1]["escorted"][4] > 0 and frame[1]["escorted"][5] <= args["shotThreshold"] and frame[1]["escorted"][2] > args["fireRangeEscortedKm"] and frame[1]["own"][9] > 0 and frame[1]["threat"][0] < .5]
            row = dict(match=number, own=match["own"], result=match["result"], aircraft_index=index,
                role="outer" if index in (1, 4) else "central", samples=len(series), first_time=series[0][0], last_time=series[-1][0],
                disappears_before_last_own_log=series[-1][0] < times[-1], last_x_km=series[-1][1]["own"][0], last_y_km=series[-1][1]["own"][1],
                max_x_km=max(frame[1]["own"][0] for frame in series), initial_ammo=series[0][1]["own"][9], last_observed_ammo=series[-1][1]["own"][9],
                observed_ammo_decrease=sum(event["amount"] for event in decreases), request_frames=sum(frame[2]["target"] > 0 for frame in series),
                requests_with_no_ammo=sum(frame[2]["target"] > 0 and frame[1]["own"][9] == 0 for frame in series),
                mws_frames=sum(frame[1]["threat"][0] > .5 for frame in series), estimated_escort_ready_frames=len(escort_ready),
                estimated_escort_range_cap_blocked_frames=len(range_blocked), first_estimated_escort_ready_time=escort_ready[0][0] if escort_ready else None,
                ammo_decrease_after_estimated_escort_request=sum(event["amount"] for event in decreases if event["previous_request_type"] == "estimated_escort"))
            aircraft.append(row)
            per_match.append(row)
            timelines.append(dict(match=number, aircraft_index=index, first_time=series[0][0], last_time=series[-1][0],
                mws_times=[frame[0] for frame in series if frame[1]["threat"][0] > .5], ammo_decreases=decreases,
                first_estimated_escort_ready_time=row["first_estimated_escort_ready_time"]))
        by_index = {row["aircraft_index"]: row for row in per_match}
        match_rows.append(dict(match=number, own=match["own"], result=match["result"], end_reason=match["detail"]["endReason"],
            own_num_alives=match["detail"]["numAlives"][match["own"]], opponent_num_alives=match["detail"]["numAlives"]["Red" if match["own"] == "Blue" else "Blue"],
            last_own_log_time=times[-1], global_step_count=match["detail"]["step_count"], own_log_frames=len(times),
            both_central_disappear_before_last_own_log=all(by_index[index]["disappears_before_last_own_log"] for index in (2, 3)),
            any_outer_without_observed_ammo_decrease=any(by_index[index]["observed_ammo_decrease"] == 0 for index in (1, 4)),
            estimated_escort_ready_frames=sum(row["estimated_escort_ready_frames"] for row in per_match),
            ammo_decrease_after_estimated_escort_request=sum(row["ammo_decrease_after_estimated_escort_request"] for row in per_match)))
    losses = [row for row in match_rows if row["result"] == "Lose"]
    assert decisions == 7169 and mismatches == 0
    summary = dict(
        status="read_only_diagnostic_complete_server_record_cause_unconfirmed", raw_sha256=source_hashes,
        h4_zip_sha256=ZIP_SHA, h4_member_sha256=source_files, h4_target_decisions_checked=decisions, h4_target_mismatches=mismatches,
        record_scope={agent: scope_check(data) for agent, data in datasets.items()},
        h4_loss_patterns=dict(total=len(losses),
            both_central_disappear_match_indices=[row["match"] for row in losses if row["both_central_disappear_before_last_own_log"]],
            outer_zero_ammo_decrease_match_indices=[row["match"] for row in losses if row["any_outer_without_observed_ammo_decrease"]],
            no_estimated_escort_ready_match_indices=[row["match"] for row in losses if row["estimated_escort_ready_frames"] == 0],
            own_num_alives_at_most_one_match_indices=[row["match"] for row in losses if row["own_num_alives"] <= 1]),
        l50_loss_survivors=[match["detail"]["numAlives"][match["own"]] for match in datasets["L50"][1:] if match["result"] == "Lose"],
        l50_step_logs_all_empty=all(not match["detail"]["logs"] for match in datasets["L50"][1:]),
        limitations=["No opponent IDs, common seeds, true escort identities, hit/kill events or own-escort position in these records.",
            "Disappearance is a log observation, not a verified death event or cause.",
            "Ammo decreases are observed between samples; final-interval launches may be unrecorded.",
            "Estimated escort eligibility does not imply native isLaunchableAt or a successful hit.",
            "All patterns are post hoc from one batch; no causal improvement or statistical superiority established."],
        new_matches=0, policy_or_model_changes=False)
    for name, data in (("verification.json", summary), ("h4_timelines.json", timelines), ("h4_matches.json", match_rows)):
        (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    for name, rows in (("h4_aircraft.csv", aircraft), ("h4_matches.csv", match_rows)):
        with (OUT / name).open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    print(json.dumps({"target_decisions": decisions, "target_mismatches": mismatches, "h4_loss_patterns": summary["h4_loss_patterns"], "l50_loss_survivors": summary["l50_loss_survivors"], "record_scope": summary["record_scope"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
