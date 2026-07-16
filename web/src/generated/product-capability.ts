const acceptedInteractiveCapability = {
  "contract_version": "1.0.0",
  "case_id": "symmetric_baseline",
  "domain_certificate_id": "de2dfd472824307b7a08618049a3d847386ca4957df525b605f69a6c4117761e",
  "exact_anchor_id": "e3eb11a4ca79d798349194cb33ee8b8cbdc3ea1aea12d9c417f38bcbd5a91d83",
  "group_ids": [
    "PF1_pair",
    "PF2_pair",
    "PF3_pair",
    "PF4_pair",
    "PF5_pair",
    "PF6_pair",
    "PF7_pair"
  ],
  "baseline_currents_hat": [
    -10.133096153790298,
    43.30068604711604,
    53.520906488657374,
    -150.24734453660434,
    77.75424996258845,
    -0.9071873127598877,
    -0.2660826551044764
  ],
  "per_group_scale_hat": [
    0.000012654844084722727,
    0.000013465096504902828,
    0.000010280614521309442,
    0.000008643203382297091,
    0.000007769513992045699,
    0.0000045418330414157434,
    0.000004030544193387121
  ],
  "normalized_radius": 0.02,
  "definition": "sum(((I-I0)/per_group_scale)^2) <= normalized_radius^2",
  "clipping_allowed": false,
  "exact_geqdsk_qualified": true
} as const;
export default acceptedInteractiveCapability;
