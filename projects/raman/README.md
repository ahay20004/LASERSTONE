# LS-RAMAN-01 local evidence intake

The owner authorized case preparation. The scoped workspace and archive indexes had no identifiable Raman manuscript or project measurements at intake. This case does not attach a manuscript, identify a material, or advance the publication gate.

The reference scanner accepts two numeric columns with Raman shift in cm⁻¹ and intensity. It records the largest sampled point within a declared window, adjacent sampling intervals and the source digest. It rejects nonmonotonic input, ties and window-edge maxima. Comparison with a published interval does not transfer that study's uncertainty or calibration to the input spectrum.

Itoh and Shirono reported 520.45 ± 0.28 cm⁻¹ with `k=2` for the undoped NMIJ CRM 5606-a silicon sample. Kauffmann's published experimental dataset is a separate sample recorded at room temperature with 532 nm excitation. Georgiev and colleagues show the effect of instrument resolution and peak models on Raman calibration. [Itoh and Shirono](https://doi.org/10.1002/jrs.6003) · [Kauffmann dataset](https://doi.org/10.12763/VUVLSZ) · [Interlaboratory study](https://pmc.ncbi.nlm.nih.gov/articles/PMC12634889/)

For the project evidence chain, retain the original manuscript outside Git and select it explicitly in the desktop workbench. Supply measurement provenance, calibration, material identity, acquisition conditions and uncertainty before interpreting experimental agreement. Keep draft exports and owner data out of tracked source and public payloads.

## Reusing prior measurements

An existing measurement can support an independent check when the claim and its target quantity are specified and the original acquisition can be traced to the project sample or a demonstrably comparable reference. Record the source digest, sample identifier, material and preparation, instrument and acquisition settings, acquisition date, calibration standard and record, repeatability, uncertainty budget and any processing applied to the original data. Use a separate verified reviewer to assess comparability, uncertainty, and independence from the model fit.

The public silicon comparison establishes reproducible sample-maximum extraction against a published interval. The historical SCAPS curves and the two saved MATLAB exchanges are simulations or numerical results. Project-specific physical validation therefore remains on hold until authorized measurements and independent review are available. The local workbench can store digest-only receipts without changing the original manuscript or advancing the publication gate.

## Reusable local pair comparison

On Windows, open the Council, enter LS-RAMAN-01 and choose **Compare Raman pair** in the research workbench. Select both text files, declare both origins, and enter the peak tolerance and minimum height. Use **Export Raman comparison** to save the result as a new local JSON file and **Save and copy evidence** to create a digest-only receipt that the local Council can resolve. The exported JSON contains comparison results and source digests. The receipt binds both input hashes and the exact exported bytes; filenames and spectra stay out of both outputs. The optional guarded height ratio remains available through the command line.

Run `python -m projects.raman.compare REFERENCE.txt SUBJECT.txt --reference-kind SYNTHETIC --subject-kind SYNTHETIC --tolerance 6 --minimum-height 0.1` from the project root, selecting the actual origin for each input. The values shown here are example parameters for synthetic data. Both files must use the same Raman-shift grid in cm⁻¹, with one numeric shift and intensity per row, as in the silicon reference scanner. Ascending and descending files are accepted. The comparator keeps the observed axis fixed and never preprocesses, resamples, or shifts a trace.

The report includes the directional matched fraction, the symmetric matched-union fraction, and the full-spectrum cosine on the fixed grid. A peak is a unique interior sample strictly higher than both neighbors and at or above the specified height. Matches are one-to-one within the stated tolerance. The symmetric score penalizes extra peaks. All fractions describe the two supplied traces. Empty or undefined comparisons report `null` rather than a score of zero.

For an optional height ratio, pass `--marker 1655 1440 10 --minimum-denominator 0.1`. The marker and floor are example analysis settings. The tool requires a readable interior maximum for each band and withholds the ratio when a marker or denominator fails its guard. Select a calibration, preprocessing method, detection settings and positive denominator floor independently before comparing experimental groups. A digitized plot remains identified as derived evidence even if two traces share a grid. The JSON includes origins and source digests without emitting spectra, classifier accuracy, or a publication or validation decision.
