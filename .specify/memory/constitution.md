# TFT RollPilot Bot Constitution

## Core Principles

### I. Shop Reroll Scope

The MVP MUST locate all five shop slots in TFT Mobile screenshots at one documented
resolution, identify the offered champions, and recommend whether to reroll or stop
against a caller-supplied list of target champions. Changes to that scope MUST be
recorded in the feature specification.

### II. Saved Screenshots First

Shop detection, champion recognition, and the resulting recommendation MUST be
verifiable from saved screenshots without an Android connection. Changes to those
behaviors MUST be verified on saved screenshots before emulator or device testing.
Verification MUST compare the five slot results against the source image and check
the recommendation against the supplied target list.

### III. Explicit Recognition Outcomes

Recognition results MUST be reported in screen order and be traceable to the five
slots in the source screenshot. The output MUST distinguish an unidentified champion
from a recognized champion and MUST identify unsupported input such as an image at
the wrong resolution. An unidentified slot MUST NOT be treated as proof that a
target champion is absent.

### IV. Testable Recommendation Rules

The reroll decision MUST be testable with slot results and a target champion list
without loading an image or connecting a device. The feature specification MUST
define the expected outcome for a target match, no match, and incomplete recognition.
Changes to the decision rules MUST verify each affected case.

### V. Separate Recommendations and Device Input

The MVP MUST report recommendations. Recognition and recommendation code MUST
operate independently of live screen capture and device input. Live capture and
input testing MUST use an explicit device test path, so running against a saved
screenshot cannot send an input event.

## Technology and Device Constraints

- The implementation MUST use Python 3.12 and `uv` for environment and dependency
  management, and OpenCV for image processing and shop-slot detection.
- Live validation MUST use ADB with an Android emulator or device. Record the tested
  screenshot resolution and device configuration with the live validation results.

## Development and Review

- Feature specifications MUST state observable acceptance criteria. Changes that
  affect recognition MUST document the supported image resolution and identify the
  screenshot cases used for verification.
- Reviews MUST record which relevant checks ran and their results. For changes to
  detection, recognition, or recommendations, record the saved-screenshot results.
  For changes to live capture or device input, also record the live validation
  results. Any required check that could not run MUST be identified for the reviewer.

## Governance

- This constitution governs project specifications, implementation plans, and reviews.
  Reviewers MUST check applicable principles and record any deviations for maintainer
  resolution before approval.
- Amendments MUST document the proposed change, its rationale, the affected
  principles or sections, and any migration needed for work in progress. A project
  maintainer MUST approve amendments.
- Use semantic versioning for amendments. Increment MAJOR for incompatible changes
  to governance or principles, MINOR for new principles or materially expanded
  guidance, and PATCH for clarifications that preserve requirements. Preserve the
  ratification date and update the amendment date for each amendment.

**Version**: 1.0.0 | **Ratified**: 2026-12-13 | **Last Amended**: 2026-12-13
