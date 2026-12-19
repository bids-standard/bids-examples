# Synthetic head CT

Example of Computed Tomography data as described by the BIDS extension proposal BEP024.

All images are synthetic: a digital head phantom, written as DICOM and converted with
dcm2niix. There is no data from any person, and the acquisition and dose values are made up.
The image files hold only their NIfTI header, to keep this repository small.

| Subject | Files | What it shows |
|---|---|---|
| `sub-01` | `_ct` | Dose modulation: `XRayTubeCurrent` and `XRayExposure` hold one value per slice, in the order of the third axis of the image |
| `sub-02` | `_ce-iodine_rec-SOFT_ct`, `_ce-iodine_rec-BONE_ct` | Contrast, and one acquisition reconstructed with two kernels |
| `sub-03` | `_ct`, `_proc-GTResampled_ct` | Gantry tilt: the image as acquired, and the copy resampled by dcm2niix to correct the tilt |

The acquired image of `sub-03` is kept as dcm2niix writes it. Its header gives the distance
between the tilted slices (4.83 mm) as the step along the patient, which was 5 mm, so use the
resampled copy for positions.

To make the headers and their sidecars again: `uv run code/make_ct001.py . <path to dcm2niix>`
