# LS-RAMAN-01 local evidence intake

The owner authorized case preparation. The scoped workspace and archive indexes had no identifiable Raman manuscript or project measurements at intake. This case does not attach a manuscript, identify a material, or advance the publication gate.

The reference scanner accepts two numeric columns with Raman shift in cm⁻¹ and intensity. It records the largest sampled point within a declared window, adjacent sampling intervals and the source digest. It rejects nonmonotonic input, ties and window-edge maxima. Comparison with a published interval does not transfer that study's uncertainty or calibration to the input spectrum.

Itoh and Shirono reported 520.45 ± 0.28 cm⁻¹ with `k=2` for the undoped NMIJ CRM 5606-a silicon sample. Kauffmann's published experimental dataset is a separate sample recorded at room temperature with 532 nm excitation. Georgiev and colleagues show the effect of instrument resolution and peak models on Raman calibration. [Itoh and Shirono](https://doi.org/10.1002/jrs.6003) · [Kauffmann dataset](https://doi.org/10.12763/VUVLSZ) · [Interlaboratory study](https://pmc.ncbi.nlm.nih.gov/articles/PMC12634889/)

For the project evidence chain, retain the original manuscript outside Git and select it explicitly in the desktop workbench. Supply measurement provenance, calibration, material identity, acquisition conditions and uncertainty before interpreting experimental agreement. Keep draft exports and owner data out of tracked source and public payloads.

## Reusing prior measurements

An existing measurement can support an independent check when the claim and its target quantity are specified and the original acquisition can be traced to the project sample or a demonstrably comparable reference. Record the source digest, sample identifier, material and preparation, instrument and acquisition settings, acquisition date, calibration standard and record, repeatability, uncertainty budget and any processing applied to the original data. Use a separate verified reviewer to assess comparability, uncertainty, and independence from the model fit.

The public silicon comparison establishes reproducible sample-maximum extraction against a published interval. The historical SCAPS curves and the two saved MATLAB exchanges are simulations or numerical results. Project-specific physical validation therefore remains on hold until authorized measurements and independent review are available. The local workbench can store digest-only receipts without changing the original manuscript or advancing the publication gate.
