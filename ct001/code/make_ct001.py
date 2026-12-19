# /// script
# requires-python = ">=3.10"
# dependencies = ["nibabel", "numpy", "pydicom>=3"]
# ///
"""Make the images and sidecars of ct001: a digital head phantom, written as DICOM and
converted with dcm2niix. Only the NIfTI header of each image is kept.

Usage: uv run make_ct001.py <dataset folder> [path to dcm2niix]
"""
import gzip
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import nibabel as nib
import numpy as np
from pydicom.dataset import Dataset, FileMetaDataset
from pydicom.uid import CTImageStorage, ExplicitVRLittleEndian, generate_uid

N, PIXEL, SLICES, THICKNESS = 64, 3.5, 30, 5.0  # pixels, mm, slices, mm


def phantom(x, y, z):
    """CT numbers (HU) at patient coordinates in mm (DICOM axes: left, posterior, superior)."""
    def inside(a, b, c, x0=0.0, y0=0.0, z0=0.0):
        return ((x - x0) / a) ** 2 + ((y - y0) / b) ** 2 + ((z - z0) / c) ** 2 <= 1

    hu = np.full(np.broadcast(x, y, z).shape, -1000.0)
    hu[inside(76, 94, 68)] = 40      # scalp
    hu[inside(71, 89, 63)] = 1000    # skull
    hu[inside(65, 83, 57)] = 35      # brain
    hu[inside(8, 26, 14, x0=-13)] = 5  # ventricles
    hu[inside(8, 26, 14, x0=13)] = 5
    hu[inside(9, 9, 9, x0=35, y0=-35, z0=20)] = 60  # a dense sphere on the left, in front
    return hu


def write_dicom(folder, name, header, *, tilt=0.0, noise=5.0):
    """One axial series. A tilted gantry turns the slices, while the table still moves along z.

    The slices turn so that dcm2niix reads the same sign from them as from the tilt tag."""
    angle = np.radians(tilt)
    row, col = np.array([1.0, 0, 0]), np.array([0, np.cos(angle), -np.sin(angle)])
    offset = (np.arange(N) - (N - 1) / 2) * PIXEL
    rng = np.random.default_rng(sum(name.encode()))
    series, study, frame = (generate_uid(entropy_srcs=[name, k]) for k in ("series", "study", "frame"))
    positions = []
    for i in range(SLICES):
        centre = np.array([0, 0, (i - (SLICES - 1) / 2) * THICKNESS])
        first = centre + offset[0] * row + offset[0] * col
        points = centre[:, None, None] + row[:, None, None] * offset + col[:, None, None] * offset[:, None]
        pixels = phantom(*points) + rng.normal(0, noise, (N, N))

        ds = Dataset()
        ds.file_meta = FileMetaDataset()
        ds.file_meta.TransferSyntaxUID = ExplicitVRLittleEndian
        ds.file_meta.MediaStorageSOPClassUID = ds.SOPClassUID = CTImageStorage
        uid = generate_uid(entropy_srcs=[name, str(i)])
        ds.file_meta.MediaStorageSOPInstanceUID = ds.SOPInstanceUID = uid
        ds.SeriesInstanceUID, ds.StudyInstanceUID, ds.FrameOfReferenceUID = series, study, frame
        ds.PatientPosition = "HFS"
        ds.Modality, ds.ImageType = "CT", ["ORIGINAL", "PRIMARY", "AXIAL"]
        ds.SeriesNumber, ds.AcquisitionNumber, ds.InstanceNumber = 1, 1, i + 1
        ds.ImagePositionPatient = [round(float(v), 4) for v in first]
        ds.ImageOrientationPatient = [round(float(v), 8) for v in (*row, *col)]
        ds.PixelSpacing, ds.SliceThickness = [PIXEL, PIXEL], THICKNESS
        ds.SpacingBetweenSlices = THICKNESS
        ds.GantryDetectorTilt = tilt
        ds.Rows = ds.Columns = N
        ds.SamplesPerPixel, ds.PhotometricInterpretation = 1, "MONOCHROME2"
        ds.BitsAllocated, ds.BitsStored, ds.HighBit, ds.PixelRepresentation = 16, 16, 15, 1
        ds.RescaleIntercept, ds.RescaleSlope, ds.RescaleType = 0, 1, "HU"
        ds.PixelData = np.round(pixels).astype("<i2").tobytes()
        for keyword, value in header.items():
            setattr(ds, keyword, value[i] if isinstance(value, list) else value)
        ds.save_as(folder / f"{i:03d}.dcm", enforce_file_format=True)
        positions.append(first)
    return positions


def slice_order(nii, positions):
    """For each slice of the NIfTI volume, the DICOM image it came from."""
    to_voxel = np.linalg.inv(nib.load(nii).affine)
    k = [(to_voxel @ [-x, -y, z, 1])[2] for x, y, z in positions]  # LPS to RAS
    order = np.argsort(k)
    assert np.allclose(np.asarray(k)[order], np.arange(len(k)), atol=0.01), "slices not matched"
    return order


# Sidecar field -> DICOM keyword.
FIELDS = {
    "Manufacturer": "Manufacturer",
    "ManufacturersModelName": "ManufacturerModelName",
    "BodyPart": "BodyPartExamined",
    "XRayTubeVoltage": "KVP",
    "XRayTubeCurrent": "XRayTubeCurrent",
    "XRayExposure": "Exposure",
    "XRayExposureTime": "ExposureTime",
    "Pitch": "SpiralPitchFactor",
    "TableSpeed": "TableSpeed",
    "SingleCollimationWidth": "SingleCollimationWidth",
    "TotalCollimationWidth": "TotalCollimationWidth",
    "FilterType": "FilterType",
    "FocalSpots": "FocalSpots",
    "ContrastBolusAgent": "ContrastBolusAgent",
    "ContrastBolusIngredient": "ContrastBolusIngredient",
    "ContrastBolusRoute": "ContrastBolusRoute",
    "ReconstructionDiameter": "ReconstructionDiameter",
    "ConvolutionKernel": "ConvolutionKernel",
    "CTDIvol": "CTDIvol",
}


def sidecar(header, order, tilt):
    fields = {"Modality": "CT"}
    for field, keyword in FIELDS.items():
        value = header.get(keyword)
        if isinstance(value, list):
            # One value per slice has no meaning once the slices are resampled.
            value = [value[i] for i in order] if order is not None else None
        if value is not None:
            fields[field] = value
    if tilt:
        fields["GantryTilt"] = tilt
    fields["AcquisitionVoxelSize"] = [PIXEL, PIXEL, THICKNESS]
    fields["ReconMatrixSize"] = [N, N]
    fields["CTDIvolUnit"] = "mGy"
    fields["DLP"] = round(header["CTDIvol"] * SLICES * THICKNESS / 10, 1)
    fields["DLPUnit"] = "mGy.cm"
    return fields


def keep_header(image, target):
    """Write the 352 bytes before the voxels: the NIfTI-1 header and its extension flag."""
    with gzip.open(image) as f:
        header = f.read(352)
    target.write_bytes(gzip.compress(header, mtime=0))


def convert(dataset, dcm2niix, subject, entities, header, *, tilt=0.0, noise=5.0):
    out = dataset / subject / "ct"
    out.mkdir(parents=True, exist_ok=True)
    name = "_".join([subject, *entities])
    with tempfile.TemporaryDirectory() as tmp:
        dicom, nifti = Path(tmp, "dicom"), Path(tmp, "nifti")
        dicom.mkdir(), nifti.mkdir()
        positions = write_dicom(dicom, name, header, tilt=tilt, noise=noise)
        subprocess.run([dcm2niix, "-z", "y", "-b", "y", "-f", "ct", "-o", nifti, dicom],
                       check=True, stdout=subprocess.DEVNULL)
        made = json.loads((nifti / "ct.json").read_text())  # one for both images of a tilted series
        for image in sorted(nifti.glob("*.nii.gz")):
            resampled = "_Tilt" in image.name
            per_slice = any(isinstance(v, list) for v in header.values())
            order = slice_order(image, positions) if per_slice and not resampled else None
            fields = sidecar(header, order, tilt)
            for key in ("ConversionSoftware", "ConversionSoftwareVersion"):
                fields[key] = made[key]
            target = out / ("_".join([name, *(["proc-GTResampled"] if resampled else []), "ct"]))
            keep_header(image, Path(f"{target}.nii.gz"))
            Path(f"{target}.json").write_text(json.dumps(fields, indent=2) + "\n")


def main(dataset, dcm2niix="dcm2niix"):
    dataset = Path(dataset)
    scanner = {"Manufacturer": "Synthetic", "ManufacturerModelName": "Digital phantom",
               "BodyPartExamined": "HEAD", "KVP": 120, "ExposureTime": 1000, "FilterType": "FLAT",
               "FocalSpots": 0.8, "ReconstructionDiameter": N * PIXEL, "ConvolutionKernel": "SOFT"}
    helical = {"SpiralPitchFactor": 0.55, "TableSpeed": 10.56, "SingleCollimationWidth": 0.6,
               "TotalCollimationWidth": 19.2}
    steady = {"XRayTubeCurrent": 250, "Exposure": 250, "CTDIvol": 45.0}

    # More current through the skull base than through the vertex.
    current = [round(320 - 6 * i + 10 * (i % 2)) for i in range(SLICES)]
    convert(dataset, dcm2niix, "sub-01", [],
            scanner | helical | {"XRayTubeCurrent": current, "Exposure": current, "CTDIvol": 42.0})

    contrast = {"ContrastBolusAgent": "Iodinated contrast medium",
                "ContrastBolusIngredient": "IODINE", "ContrastBolusRoute": "IV"}
    for kernel, noise in (("SOFT", 5.0), ("BONE", 25.0)):
        convert(dataset, dcm2niix, "sub-02", ["ce-iodine", f"rec-{kernel}"],
                scanner | helical | steady | contrast | {"ConvolutionKernel": kernel}, noise=noise)

    convert(dataset, dcm2niix, "sub-03", [], scanner | steady, tilt=15.0)


if __name__ == "__main__":
    main(*sys.argv[1:])
