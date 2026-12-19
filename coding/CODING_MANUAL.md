# Coding manual: Promised vs. Built (gold standard, 60 projects)

Two coders work **independently** and **blind**: do not open `logs/`, `data/derived/llm_*`, `control/` or the paper draft until both files are final. Do not discuss projects with each other before both are done. Time: about 4 minutes per project, 4 hours in total.

Files: `coding/coder_A.csv` and `coding/coder_B.csv` (identical blank sheets; one per coder). Columns to fill are marked `CODE_`. Read only the title and summary in the sheet. Do not search the web for the project, except for the map task in step 4.

## 1. CODE_intervention_type (one value)
| Value | Use when the main physical work is | Cue words |
|---|---|---|
| new_building | a building that did not exist before | construction of, new building, building a kindergarten |
| building_extension | new ground floor area added to an existing building | extension, enlargement, new body/wing, annex |
| building_rehabilitation | work on an existing building without new ground footprint, interiors, installations, a storey added on top | rehabilitation, modernisation, consolidation, restoration, refurbishment, change of destination |
| energy_renovation | thermal or energy works on existing buildings | energy efficiency, thermal rehabilitation, insulation, roof solar panels |
| road_new | a road, bypass or motorway on a new alignment | new road, bypass, motorway section |
| road_upgrade | an existing road or street paved, widened, rebuilt | modernisation of county road DJ, asphalting streets |
| other_linear | tram/rail track, cycle lane, footpath network, water or sewer pipes | tram line, cycle track, water supply network |
| public_space | park, square, playground, parking area, green zone | park arrangement, green area, parking |
| equipment_only | equipment, vehicles, machinery, no works | endowment, acquisition of equipment, buses |
| non_physical | training, services, studies, staff | training, social services, feasibility study |

If several apply, choose the one with the largest **new** footprint (a school rehabilitation with an extension is `building_extension`).

## 2. CODE_new_footprint (yes / no / unclear)
yes = the works change what is on the ground (new building, extension, new or newly paved road or surface, new park). unclear = the text does not say.

## 3. CODE_visible_submetre and CODE_visible_10m (yes / no / unclear)
Would the change be visible on aerial imagery at 0.3–0.5 m (submetre) or on 10 m satellite imagery? Rule of thumb: submetre sees new buildings, extensions of about 50 m² or more, paving, parks; 10 m sees only footprints of about 1,000 m² or more or a new road alignment.

## 4. Location
- CODE_multi_site: yes if the works are on several separate sites.
- CODE_site_text: copy the most precise location phrase from the text.
- CODE_site_specificity: address / named_facility / road_segment / locality / county_or_wider / none.
- CODE_locality, CODE_county: as named in the text (Romanian spelling if you know it); leave empty if not named. Do not take the county from the beneficiary's seat.
- CODE_lat, CODE_lon (only if site_specificity is address, named_facility or road_segment): find the site on Google Maps or OpenStreetMap and copy the coordinates of the building or road centre. Leave empty if you cannot find it within 3 minutes. CODE_loc_confidence: high / low.

## 5. After both files are final
Run `python3 src/05_agreement.py` (human–human agreement), then meet for one hour to adjudicate disagreements into `coding/adjudicated.csv` (same columns). Only then look at model output.
