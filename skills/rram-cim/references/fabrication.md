# From layout to fabrication

Use this checklist when a design has a budget or a proposed foundry. The linked prices are a historical comparison checked on 2026-12-30. Obtain current written terms before committing funds.

## Define what the supplier must deliver

1. Specify the switching film and both electrodes. Ask whether the service delivers a deposited film, an electrically accessible test structure, an array, a CMOS die or a packaged, functionally tested device.
2. For compute in memory, check individual programming, current compliance, simultaneous row activation, analog column access and the sensing interface. A digital memory macro may expose only a read/write bus.
3. Confirm access to process rules and models, including forming, write voltage limits, thermal budget, endurance and resistance distributions. A successful layout check against the base CMOS rules leaves the added material stack unverified.
4. For post-processing, ask whether the supplier accepts diced chips or requires whole wafers. Agree on the top metal, passivation openings, alignment marks and planarization before ordering the substrate.
5. Request a total minimum order and a separate cost for obtaining one working sample. Itemize design porting, masks, special processing, dicing, packaging, forming, tests, freight and taxes. Keep academic subsidies and open-source discounts conditional until eligibility is confirmed.

The [English and Traditional Chinese request template](https://github.com/bally65/rram-cim-skill/blob/main/docs/quote-request.md) separates test structures, a complete integrated prototype and alternative materials.

## Worked example

The [eight-feature predictor](https://github.com/bally65/rram-cim-skill/blob/main/docs/SINGLE_ENDED.md#eight-feature-example) has 512 single-ended input bits, 512 differential projection bits and 64 physical references. This gives 1,024 independent bits and 1,600 proposed devices. The experimental 161 × 111.52 µm tile occupies 0.01795472 mm² before a standalone pad frame and seal ring. Layer 201/0 marks candidate locations between M2 and M3. The fabrication process for those locations is unresolved.

The [2024 Tiny Tapeout offer](https://tinytapeout.com/news/tt08-open/) covered a shared chip and development board. Its US$150 price provides no evidence of support for custom TiOₓ processing. A [published 180 nm demonstration](https://doi.org/10.1016/j.nanoen.2025.110999) integrated a different TiOₓ array above CMOS using purpose-designed top-metal contacts. The existing layout would need new connections and verification to follow that approach.

For TiO₂ test devices and arrays, [Fraunhofer ENAS](https://www.enas.fraunhofer.de/en/Business_Units/Process,_Device_and_Packaging_Technology/Nanotechnological_Components_and_Systems/Memristive_Devices.html) describes fabrication, integration research and characterization. [TSRI](https://www.tsri.org.tw/tw/tpd/tipfab_detail.jsp?newsId=2021102803) lists research support for resistive memory and circuit integration in Taiwan. Confirm material, project eligibility and scope with either facility. The complete TiOₓ design has no confirmed manufacturing price.

## Alternative stack with published fees

[IHP SG13G2 MEMRES](https://www.ihp-microelectronics.com/services/research-and-prototyping-service/mpw-prototyping-service/schedule-price-list) uses TiN/HfO₂₋ₓ/TiN. Titanium nitride forms the electrodes. The switching layer is hafnium oxide. Porting requires new device models, process rules and validation.

The following arithmetic uses the [EUROPRACTICE 2027 IHP tables](https://europractice-ic.com/schedules-prices-2027/) for a design of **exactly 0.8 mm² including seal ring**. This matches the standard minimum fabrication charge for the base process. Smaller dies require confirmation. Rates are in euros. The last column is the run fee plus area times the sum of both area rates.

| Illustrative access route | Fixed fee | Base per mm² | MEMRES per mm² | Bare-die order |
| --- | ---: | ---: | ---: | ---: |
| Industry | 2,500 | 7,300 | 600 | 8,820 |
| Eligible non-EU education or publicly funded research | 2,000 | 6,205 | 510 | 7,372 |
| Qualifying European academic discount | 2,000 | 5,110 | 450 | 6,448 |

The standard delivery is 40 diced samples. Dividing by 40 gives an allocation per delivered die, with no guarantee of functional yield or single-die ordering. The comparison excludes engineering, packaging and application testing. These figures apply only to the HfO₂₋ₓ example. The [open-silicon program](https://dk.ihp-microelectronics.com/OpenSourceRequest.php) has separate licensing and participation conditions. Verify module availability before applying any discount.

Open `docs/fabrication-cost.zh-TW.html` from the full source archive in a browser to adjust area, exchange rates and budget. The [release downloads](https://github.com/bally65/rram-cim-skill/releases) include the standalone calculator.
