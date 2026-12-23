# dwi_deriv_afq

This example is a BIDS **derivative** dataset. It shows how the outputs of a
diffusion MRI tractometry pipeline are stored under BIDS Extension Proposal
**BEP046** (diffusion tractography,
[bids-specification#2333](https://github.com/bids-standard/bids-specification/pull/2333)):
tractograms with the `_tractogram` suffix in TRX format (`.trx`) with JSON
sidecars. Whole-brain tractograms have no `tract-` entity; the bundles
recognized by pyAFQ carry a `tract-<label>` entity, and bundles in one
hemisphere also carry `hemi-L` or `hemi-R` (for example,
`hemi-L_tract-Arcuate`). All tractograms carry `prop-prob`, since pyAFQ
tracked them with probabilistic tractography. The seed and stopping
masks used for tracking are included as `_mask` images.

The diffusion model maps from the same pyAFQ run (DKI and CSD, `_dwimap`
files from **BEP016**,
[bids-specification#2258](https://github.com/bids-standard/bids-specification/pull/2258))
and the `_b0ref` images are not included yet. They will be added once BEP016
is merged into the BEP046 branch. Until then, the tractogram sidecars still
refer to the CSD fiber orientation map that tracking used, so those BIDS URIs
point to files that are not in this example yet.

The data come from three subjects of the Healthy Brain Network (HBN),
preprocessed with QSIPrep (HBN-POD2) and then processed with pyAFQ 2.1.
The full outputs are available on brainlife.io:
https://brainlife.io/project/6b21b90f42aac8c923ce0006

All imaging files (`.nii.gz`, `.trx`) have been truncated to 0 bytes; the JSON
sidecars are kept as written by the pipeline. Files that a sidecar refers to
(seed and stopping masks, the fiber orientation map used for tracking) are
referenced with BIDS URIs relative to this dataset's root (`bids::sub-.../dwi/...`).
