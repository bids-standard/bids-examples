# dwi_deriv_afq

This example is a BIDS **derivative** dataset. It shows how the outputs of a
diffusion MRI tractometry pipeline are stored under two BIDS Extension
Proposals:

- **BEP016** (diffusion model derivatives,
  [bids-specification#2258](https://github.com/bids-standard/bids-specification/pull/2258)):
  model parameter maps with the `_dwimap` suffix and the `model-` and `param-`
  entities (DKI and CSD), plus `_b0ref` and `_mask` images.
- **BEP046** (diffusion tractography,
  [bids-specification#2333](https://github.com/bids-standard/bids-specification/pull/2333)):
  tractograms with the `_tractogram` suffix in TRX format (`.trx`) with JSON
  sidecars. Whole-brain tractograms have no `tract-` entity; the bundles
  recognized by pyAFQ carry a `tract-<label>` entity.

The data come from three subjects of the Healthy Brain Network (HBN),
preprocessed with QSIPrep (HBN-POD2) and then processed with pyAFQ 2.1.
The full outputs are available on brainlife.io:
https://brainlife.io/project/6b21b90f42aac8c923ce0006

All imaging files (`.nii.gz`, `.trx`) have been truncated to 0 bytes; the JSON
sidecars are kept as written by the pipeline. Files that a sidecar refers to
(seed and stopping masks, the fiber orientation map used for tracking) are
referenced with BIDS URIs relative to this dataset's root (`bids::sub-.../dwi/...`).
