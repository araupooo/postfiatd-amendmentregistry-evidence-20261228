# postfiatd feature/amendment registry: definitions, supported set, obsolete handling

Static source analysis at pinned commit
`0085a1ff885d6a446369cf73a4430f75af22be55`. Scope is the registry itself:
how amendments are defined, named, identified, classified as
supported/unsupported/obsolete/retired, and looked up. Voting mechanics
(majority calculation, validation voting, amendment pseudo-transaction
application) are out of scope except where a registry field records a
default vote behavior. A synthetic Python standard-library model
(`harness/model.py`) checks 54/54 hand-derived cases; it does **not**
execute postfiatd.

## 1. One macro list is the registry source of truth

`include/xrpl/protocol/detail/features.macro` (165 lines) lists every
amendment, newest first: "Add new amendments to the top of this list.
Keep it sorted in reverse chronological order" (features.macro:32-33).
The file refuses to compile without all three macro definitions
(features.macro:20-28). Census at the pinned commit, counted from the
macro invocations:

| Kind | Count |
|---|---:|
| `XRPL_FEATURE` | 41 |
| `XRPL_FIX` | 50 |
| `XRPL_RETIRE` | 16 |
| Total registered | 107 |

By (Supported, VoteBehavior): yes/DefaultYes 64, yes/DefaultNo 17,
yes/Obsolete 4, no/DefaultNo 6, plus 16 retired. The six unsupported
entries are `fixBatchInnerSigs` (features.macro:35), `DynamicMPT`
(:39), `fixDelegateV1_1` (:41), `Batch` (:51), `PermissionDelegation`
(:53), and `InvariantsV1_1` (:67) — registered names shown after the
`fix` prefix rule of section 2. Two entries are postfiatd-specific
features, `PF_AccountExclusion` and `PF_ValidatorVoteTracking`, both
Supported::yes / DefaultNo (features.macro:45-46).

The same macro file is included three times with different macro
definitions: to count `numFeatures` (Feature.h:96-121), to declare the
extern `feature<Name>` / `fix<Name>` variables (Feature.h:357-375,
retired names expand to nothing at Feature.h:366), and to define and
register those variables (Feature.cpp:429-455). Adding an amendment is
therefore a one-line macro edit; declaration, definition, count, and
registration cannot drift apart.

## 2. Names and identifiers

Registration name mangling differs by kind (Feature.cpp:436-448):
`XRPL_FEATURE(Name, ...)` registers the bare string `"Name"` as
`featureName`; `XRPL_FIX(Name, ...)` registers `"fixName"` as
`fixName`; `XRPL_RETIRE(Name)` registers the bare `"Name"` via
`retireFeature` as a deprecated `retiredName` variable. Retired names
that already carry the prefix in the macro (`fix1368`, `fix1373`,
`fix1201`, `fix1512`, `fix1523`, `fix1528`, features.macro:154-162)
are registered verbatim, not double-prefixed.

The amendment ID is `sha512Half` of the registered name bytes
(Feature.cpp:266), i.e. the first 256 bits of the SHA-512 digest
(digest.h:165-168, result conversion at digest.h:193-196). The ID is
therefore a pure function of the registered name: renaming an entry or
moving it between FEATURE and FIX changes its ID, which is a different
amendment as far as the ledger Amendments object is concerned.

## 3. Registration rules and guards

All registration happens during static initialization, in macro order,
and a final static sets the registry read-only (Feature.cpp:457-464).
`registerFeature` (Feature.cpp:250-301) enforces, each failure raising
`LogicError`:

- No registration after startup: `check(!readOnly, ...)`
  (Feature.cpp:255).
- Unsupported implies DefaultNo: `support == Supported::yes ||
  vote == VoteBehavior::DefaultNo` (Feature.cpp:256-258). An
  unsupported amendment can be neither DefaultYes nor Obsolete.
- Capacity: `features.size() < detail::numFeatures`
  (Feature.cpp:262-264), where `numFeatures` is the macro count
  (Feature.h:107-114; the header notes it may be larger than the
  registered count but must not be smaller, Feature.h:107-110).
- Uniqueness by name: a second registration of the same name raises
  "Duplicate feature registration" (Feature.cpp:298-300). The
  collection is a multi-index container keyed uniquely by index,
  feature ID, and name (Feature.cpp:112-130), and post-insert checks
  assert counter and size invariants (Feature.cpp:286-295):
  up+down votes equals the supported-map size, supported size does not
  exceed defined size, and defined size equals the all-amendments size.

The two public enums are `VoteBehavior { Obsolete = -1, DefaultNo = 0,
DefaultYes }` and `AmendmentSupport { Retired = -1, Supported = 0,
Unsupported }` (Feature.h:87-88). The internal `Supported` bool enum
is private to Feature.cpp:55.

## 4. Classification: all vs supported, obsolete vs retired

Two maps are populated at registration (Feature.cpp:269-285):

- `allAmendments()` (Feature.h:90-92) classifies every registered
  name: Obsolete vote maps to `AmendmentSupport::Retired` regardless
  of the supported flag; otherwise yes maps to `Supported` and no to
  `Unsupported` (Feature.cpp:270-275). At the pinned commit:
  Supported 81, Unsupported 6, Retired 20.
- `supportedAmendments()` (Feature.h:123-127) contains only
  Supported::yes entries with their vote behavior — including obsolete
  and retired entries, because `retireFeature` registers as
  yes/Obsolete (Feature.cpp:394-399). Size at the pinned commit: 101.

Vote counters follow the supported map: DefaultYes increments up-votes,
anything else in the supported map (DefaultNo, Obsolete, retired)
increments down-votes (Feature.cpp:278-284). At the pinned commit
`numUpVotedAmendments()` (Feature.h:138-141) is 64 and
`numDownVotedAmendments()` (Feature.h:129-134) is 37 (17 DefaultNo +
4 obsolete + 16 retired). "Down-voted" here is a registry counter, not
a statement that obsolete/retired amendments are actively voted
against; the header documents obsolete features as not votable
(Feature.h:61-64).

Obsolete vs retired is a code-presence distinction, not a support
distinction. The four obsolete entries (`fixNFTokenNegOffer`,
`fixNFTokenDirV1`, `NonFungibleTokensV1`, `CryptoConditionsSuite`,
features.macro:139-142) "must remain supported because they could
potentially get enabled" and may still have feature-controlled code
(features.macro:128-138). The sixteen retired entries
(features.macro:148-163) have been active at least two years, their
pre-amendment code is removed, and the identifiers are deprecated
(features.macro:144-147; `[[deprecated]]` at Feature.cpp:442-445), but
they "must remain registered and supported indefinitely" because they
may exist in the ledger Amendments object; removing the definition
would amendment-block the node (Feature.h:70-81).

## 5. Lifecycle rules recorded in the header

Feature.h:33-81 documents the lifecycle the registry fields encode:
start as Supported::no / DefaultNo (Feature.h:37-39); flip to
Supported::yes when complete (Feature.h:45-46); newly supported
amendments generally stay DefaultNo so external governance decides
activation, with DefaultYes reserved for communicated high-priority
fixes (Feature.h:48-55); a supported feature that was ever released
can never return to Supported::no — use VoteBehavior::Obsolete to stop
voting while still handling enablement, and only remove the code once
every client that could vote for it is amendment-blocked
(Feature.h:57-67); retire by moving the macro line to the retired
section as XRPL_RETIRE (Feature.h:70-76).

## 6. Lookups and the feature bitset

`FeatureBitset` is a `std::bitset<detail::numFeatures>` (107 bits at
the pinned commit) with feature-ID-based set/test/reset/flip
(Feature.h:157-159, 211-247) and `foreachFeature` iteration in index
order (Feature.h:348-355). Index assignment is registration (macro)
order. Lookup behavior differs by direction:

- `getRegisteredFeature(name)` returns `std::nullopt` for an unknown
  name (Feature.cpp:228-238).
- `featureToBitsetIndex(id)` raises `LogicError("Invalid Feature ID")`
  for an unknown ID (Feature.cpp:312-324).
- `bitsetIndexToFeature(i)` raises `LogicError("Invalid FeatureBitset
  index")` out of range (Feature.cpp:326-334, via getByIndex at
  Feature.cpp:137-144).
- `featureToName(id)` never fails: unknown IDs render as their hex
  string (Feature.cpp:336-345).

The read-only assertions on lookup paths are `XRPL_ASSERT` startup
checks (e.g. Feature.cpp:232-234, 315-317), distinct from the
`LogicError` guards above.

## 7. Registry support is not enablement

Whether an amendment is in effect is decided by `Rules`, not by the
registry: `Rules::enabled` is true iff the ID is in the preset set or
in the ledger Amendments set carried by the rule set (Rules.cpp:99-106,
construction from presets plus amendments at Rules.cpp:83-91; public
interface Rules.h:87-89). A Supported::yes amendment that has not been
enabled on-ledger is not enabled; conversely the Rules check itself
does not consult the supported map. One registry-aware special case:
querying `NonFungibleTokensV1`, `fixNFTokenNegOffer`, or
`fixNFTokenDirV1` also returns true when `NonFungibleTokensV1_1` is
enabled, because V1_1 subsumes their functionality (Rules.cpp:142-158).
That is why those three obsolete entries can be functionally live via
their successor while remaining Obsolete in the registry.

## 8. Harness

`harness/model.py` is a synthetic standard-library model; it does not
execute postfiatd. It encodes the census above, name mangling,
SHA512-Half IDs, registration guards, all/supported classification,
vote counters, lookup asymmetry, Rules enablement, the V1_1
implication, and documented lifecycle transitions, and checks
54/54 cases. Unedited output is in `logs/harness.log` and
`logs/harness.json`: passed 54/54, digest
`sha256:0aca5dfc59115a1948715064b56d4002620b0e7124ff5c42b5d20f3617e6334b`.

## 9. Limits

Static analysis of the pinned tree only; no upstream code was executed.
Counts are macro-invocation counts at the pinned commit, verified by
`scripts/verify-upstream-pin.sh` file hashes. Runtime behavior of
voting, majority, and amendment application is out of scope.
