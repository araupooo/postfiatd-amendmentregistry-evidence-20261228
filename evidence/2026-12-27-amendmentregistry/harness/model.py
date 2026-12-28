#!/usr/bin/env python3
"""Synthetic stdlib model of postfiatd feature/amendment registry rules.

This harness does NOT execute postfiatd. It re-implements, in miniature,
registry rules read from the pinned source: macro kinds and name mangling,
SHA512-Half identifiers, Supported/VoteBehavior validation, all/supported
classification (including obsolete and retired handling), vote counters,
duplicate/capacity/read-only guards, bitset-index/name lookups, and the
registry-vs-Rules enabled distinction. See REPORT.md for file:line citations.
Registry census constants below are the counts read from features.macro at
the pinned commit; the miniature registry itself uses synthetic entries.
"""
import argparse, hashlib, json, sys

# Census read from features.macro at the pinned commit (see REPORT.md).
CENSUS = {"feature": 41, "fix": 50, "retire": 16, "total": 107,
          "yes_default_yes": 64, "yes_default_no": 17, "yes_obsolete": 4,
          "no_default_no": 6, "supported_map": 101, "up_votes": 64,
          "down_votes": 37, "all_supported": 81, "all_unsupported": 6,
          "all_retired": 20}
UNSUPPORTED = ["fixBatchInnerSigs", "DynamicMPT", "fixDelegateV1_1",
               "Batch", "PermissionDelegation", "InvariantsV1_1"]
OBSOLETE = ["fixNFTokenNegOffer", "fixNFTokenDirV1",
            "NonFungibleTokensV1", "CryptoConditionsSuite"]
RETIRED = ["MultiSign", "TrustSetAuth", "FeeEscalation", "PayChan",
           "CryptoConditions", "TickSize", "fix1368", "Escrow", "fix1373",
           "EnforceInvariants", "SortedDirectories", "fix1201", "fix1512",
           "fix1523", "fix1528", "FlowCross"]

def feature_id(name):
    """SHA512-Half: first 256 bits of SHA-512 of the registered name."""
    return hashlib.sha512(name.encode()).digest()[:32]

def registered_name(kind, name):
    # XRPL_FIX registers "fix"+name; XRPL_FEATURE/XRPL_RETIRE register bare.
    return "fix" + name if kind == "fix" else name

class LogicError(Exception):
    pass

class Registry:
    def __init__(self, capacity):
        self.capacity = capacity
        self.order = []          # registered names, registration order
        self.by_name = {}        # name -> id bytes
        self.all = {}            # name -> Retired/Supported/Unsupported
        self.supported = {}      # name -> vote, only Supported::yes
        self.up = 0
        self.down = 0
        self.read_only = False
    def register(self, name, support, vote):
        if self.read_only:
            raise LogicError("Attempting to register a feature after startup.")
        if not (support == "yes" or vote == "DefaultNo"):
            raise LogicError("Invalid feature parameters. Must be supported to be up-voted.")
        if name in self.by_name:
            raise LogicError("Duplicate feature registration")
        if len(self.order) >= self.capacity:
            raise LogicError("More features defined than allocated.")
        fid = feature_id(name)
        self.order.append(name); self.by_name[name] = fid
        if vote == "Obsolete":
            self.all[name] = "Retired"
        else:
            self.all[name] = "Supported" if support == "yes" else "Unsupported"
        if support == "yes":
            self.supported[name] = vote
            if vote == "DefaultYes":
                self.up += 1
            else:
                self.down += 1
        assert self.up + self.down == len(self.supported)
        assert len(self.supported) <= len(self.order)
        assert len(self.order) == len(self.all)
        return fid
    def retire(self, name):
        return self.register(name, "yes", "Obsolete")
    def finish(self):
        self.read_only = True
        return True
    def get_registered(self, name):
        return self.by_name.get(name)
    def to_index(self, fid):
        for i, n in enumerate(self.order):
            if self.by_name[n] == fid:
                return i
        raise LogicError("Invalid Feature ID")
    def index_to_id(self, i):
        if i >= len(self.order):
            raise LogicError("Invalid FeatureBitset index")
        return self.by_name[self.order[i]]
    def to_name(self, fid):
        for n in self.order:
            if self.by_name[n] == fid:
                return n
        return fid.hex().upper()

def rules_enabled(fid, presets, ledger, registry=None):
    """Rules::enabled: preset OR ledger Amendments set, plus the
    NonFungibleTokensV1_1 implication for its three predecessors."""
    if registry is not None:
        name = registry.to_name(fid)
        if name in ("NonFungibleTokensV1", "fixNFTokenNegOffer",
                    "fixNFTokenDirV1"):
            v11 = registry.get_registered("NonFungibleTokensV1_1")
            if v11 is not None and (v11 in presets or v11 in ledger):
                return True
    return fid in presets or fid in ledger

def lifecycle_ok(old, new, ever_released):
    """Documented transitions: supported-in-a-release can never return to
    unsupported; obsolete is the route to stop voting; retired stays."""
    if old == "yes" and new == "no" and ever_released:
        return False
    if old == "retired" and new == "removed":
        return False
    return True

CASES = []
def case(name, fn):
    CASES.append((name, fn))
def raises(fn, text):
    try:
        fn()
    except LogicError as e:
        return text in str(e)
    return False
def fresh(capacity=8):
    return Registry(capacity)
def sample():
    r = Registry(107)
    r.register("LendingProtocol", "yes", "DefaultNo")
    r.register("fixDirectoryLimit", "yes", "DefaultNo")
    r.register("DynamicMPT", "no", "DefaultNo")
    r.register("AMM", "yes", "DefaultYes")
    r.register("NonFungibleTokensV1", "yes", "Obsolete")
    r.register("fixNFTokenNegOffer", "yes", "Obsolete")
    r.register("fixNFTokenDirV1", "yes", "Obsolete")
    r.register("NonFungibleTokensV1_1", "yes", "DefaultYes")
    r.retire("MultiSign")
    r.finish()
    return r

# census / macro kinds (10)
case("census-total-107", lambda: CENSUS["total"] == 107)
case("census-kinds-sum", lambda: CENSUS["feature"] + CENSUS["fix"] + CENSUS["retire"] == 107)
case("census-supported-map-101", lambda: 107 - CENSUS["no_default_no"] == CENSUS["supported_map"])
case("census-up-down-sum-supported", lambda: CENSUS["up_votes"] + CENSUS["down_votes"] == 101)
case("census-down-includes-obsolete-retired", lambda: CENSUS["down_votes"] == 17 + 4 + 16)
case("census-all-classes-sum", lambda: CENSUS["all_supported"] + CENSUS["all_unsupported"] + CENSUS["all_retired"] == 107)
case("census-all-retired-obsolete-plus-retire", lambda: CENSUS["all_retired"] == 4 + 16)
case("census-unsupported-list-six", lambda: len(UNSUPPORTED) == 6 and len(set(UNSUPPORTED)) == 6)
case("census-obsolete-list-four", lambda: len(OBSOLETE) == 4)
case("census-retired-list-sixteen", lambda: len(RETIRED) == 16 and "fix1368" in RETIRED)

# name mangling / identifiers (8)
case("fix-name-prefixed", lambda: registered_name("fix", "DirectoryLimit") == "fixDirectoryLimit")
case("feature-name-bare", lambda: registered_name("feature", "AMM") == "AMM")
case("retire-name-bare-even-fixlike", lambda: registered_name("retire", "fix1368") == "fix1368")
case("id-is-sha512-half-32-bytes", lambda: len(feature_id("AMM")) == 32)
case("id-first-half-of-sha512", lambda: feature_id("AMM") == hashlib.sha512(b"AMM").digest()[:32])
case("id-name-sensitive", lambda: feature_id("AMM") != feature_id("amm"))
case("id-fix-prefix-changes-id", lambda: feature_id("fixDirectoryLimit") != feature_id("DirectoryLimit"))
case("id-deterministic", lambda: feature_id("Batch") == feature_id("Batch"))

# registration validation (10)
case("register-yes-defaultno", lambda: fresh().register("A", "yes", "DefaultNo") == feature_id("A"))
case("register-yes-defaultyes", lambda: fresh().register("A", "yes", "DefaultYes") == feature_id("A"))
case("register-no-defaultno", lambda: fresh().register("A", "no", "DefaultNo") == feature_id("A"))
case("register-no-defaultyes-rejected", lambda: raises(lambda: fresh().register("A", "no", "DefaultYes"), "Must be supported"))
case("register-no-obsolete-rejected", lambda: raises(lambda: fresh().register("A", "no", "Obsolete"), "Must be supported"))
case("register-duplicate-rejected", lambda: raises(lambda: (lambda r: (r.register("A", "yes", "DefaultNo"), r.register("A", "yes", "DefaultNo")))(fresh()), "Duplicate"))
case("register-capacity-exceeded", lambda: raises(lambda: (lambda r: (r.register("A", "yes", "DefaultNo"), r.register("B", "yes", "DefaultNo")))(fresh(1)), "More features"))
case("register-at-capacity-ok", lambda: (lambda r: (r.register("A", "yes", "DefaultNo"), len(r.order) == 1)[1])(fresh(1)))
case("register-after-readonly-rejected", lambda: raises(lambda: (lambda r: (r.finish(), r.register("A", "yes", "DefaultNo")))(fresh()), "after startup"))
case("retire-registers-yes-obsolete", lambda: (lambda r: (r.retire("MultiSign"), r.supported["MultiSign"] == "Obsolete" and r.all["MultiSign"] == "Retired")[1])(fresh()))

# classification / counters (10)
case("all-supported-class", lambda: sample().all["AMM"] == "Supported")
case("all-unsupported-class", lambda: sample().all["DynamicMPT"] == "Unsupported")
case("all-obsolete-is-retired-class", lambda: sample().all["NonFungibleTokensV1"] == "Retired")
case("all-retired-is-retired-class", lambda: sample().all["MultiSign"] == "Retired")
case("supported-map-excludes-unsupported", lambda: "DynamicMPT" not in sample().supported)
case("supported-map-includes-obsolete", lambda: sample().supported["NonFungibleTokensV1"] == "Obsolete")
case("supported-map-includes-retired", lambda: sample().supported["MultiSign"] == "Obsolete")
case("up-votes-count-defaultyes-only", lambda: sample().up == 2)
case("down-votes-count-rest-of-supported", lambda: sample().down == 6)
case("counters-sum-to-supported", lambda: sample().up + sample().down == len(sample().supported))

# lookups / bitset index (8)
case("get-registered-known", lambda: sample().get_registered("AMM") == feature_id("AMM"))
case("get-registered-unknown-none", lambda: sample().get_registered("NoSuch") is None)
case("index-registration-order", lambda: sample().to_index(feature_id("AMM")) == 3)
case("index-round-trip", lambda: sample().index_to_id(sample().to_index(feature_id("MultiSign"))) == feature_id("MultiSign"))
case("index-unknown-id-logic-error", lambda: raises(lambda: sample().to_index(b"\x00" * 32), "Invalid Feature ID"))
case("index-out-of-range-logic-error", lambda: raises(lambda: sample().index_to_id(107), "Invalid FeatureBitset index"))
case("name-known", lambda: sample().to_name(feature_id("AMM")) == "AMM")
case("name-unknown-is-hex-not-error", lambda: sample().to_name(b"\xab" * 32) == "AB" * 32)

# registry vs Rules enabled / lifecycle (8)
case("supported-not-enabled-without-ledger", lambda: not rules_enabled(feature_id("AMM"), set(), set(), sample()))
case("enabled-via-ledger-set", lambda: rules_enabled(feature_id("AMM"), set(), {feature_id("AMM")}, sample()))
case("enabled-via-preset", lambda: rules_enabled(feature_id("AMM"), {feature_id("AMM")}, set(), sample()))
case("unsupported-id-enabled-if-in-ledger-set", lambda: rules_enabled(feature_id("DynamicMPT"), set(), {feature_id("DynamicMPT")}, sample()))
case("nft-v11-implies-v1", lambda: rules_enabled(feature_id("NonFungibleTokensV1"), set(), {feature_id("NonFungibleTokensV1_1")}, sample()))
case("nft-v11-implies-fix-neg-offer", lambda: rules_enabled(feature_id("fixNFTokenNegOffer"), {feature_id("NonFungibleTokensV1_1")}, set(), sample()))
case("lifecycle-released-yes-to-no-forbidden", lambda: not lifecycle_ok("yes", "no", True) and lifecycle_ok("yes", "no", False))
case("lifecycle-obsolete-and-retired-removal", lambda: lifecycle_ok("yes", "obsolete", True) and not lifecycle_ok("retired", "removed", True))

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--json-out"); ap.add_argument("--log-out")
    args = ap.parse_args(); results = []; lines = []
    lines.append("synthetic amendmentregistry harness: stdlib model, does NOT execute postfiatd")
    for name, fn in CASES:
        try:
            ok = bool(fn())
        except Exception as exc:
            ok, name = False, f"{name} (error: {exc})"
        results.append({"case": name, "pass": ok})
        lines.append(f"{'PASS' if ok else 'FAIL'} {name}")
    passed = sum(r["pass"] for r in results)
    digest = hashlib.sha256(json.dumps(results, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    lines.append(f"passed {passed}/{len(results)}")
    lines.append(f"digest sha256:{digest}")
    payload = {"harness": "synthetic-stdlib-model", "executes_postfiatd": False,
               "passed": passed, "total": len(results), "digest_sha256": digest, "results": results}
    log = "\n".join(lines) + "\n"; sys.stdout.write(log)
    if args.json_out:
        with open(args.json_out, "w") as f:
            json.dump(payload, f, indent=2, sort_keys=True); f.write("\n")
    if args.log_out:
        with open(args.log_out, "w") as f:
            f.write(log)
    return 0 if passed == len(results) else 1

if __name__ == "__main__":
    raise SystemExit(main())
