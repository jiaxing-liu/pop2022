import { expect, test } from "vitest";

import {
  acceptedPhysicalConfigSha256,
  exactGEQDSKFromJob,
  makeExactGEQDSKRequest,
} from "@/data/geqdsk";
import {
  exactGEQDSKResponse,
  exactResponse,
  geqdskManifestSha256,
  interactive,
  job,
} from "../fixtures";

function fixture() {
  const deltas = Object.fromEntries(interactive.group_ids.map((group) => [group, 0]));
  const request = makeExactGEQDSKRequest("geqdsk-binding", interactive, deltas);
  const response = exactGEQDSKResponse("geqdsk-binding");
  const completed = {
    ...job("succeeded", "geqdsk-binding"),
    kind: "exact_geqdsk" as const,
    result: response,
    artifact_manifest_sha256: geqdskManifestSha256,
  };
  return { request, response, completed };
}

test("accepted GEQDSK request is complete and same-state response is accepted", () => {
  const { request, response, completed } = fixture();
  expect(request.payload.physical_config.reference_major_radius_m).toBe(1.7);
  expect(request.payload.physical_config.plasma_current_sign).toBe(-1);
  expect(response.provenance.physical_config_sha256).toBe(acceptedPhysicalConfigSha256);
  expect(exactGEQDSKFromJob(completed, request, interactive, exactResponse())).toBe(response);
});

test("GEQDSK request rejects non-finite current deltas", () => {
  const deltas = Object.fromEntries(interactive.group_ids.map((group) => [group, 0]));
  deltas.PF1_pair = Number.NaN;
  expect(() => makeExactGEQDSKRequest("invalid-current", interactive, deltas)).toThrow();
});

test.each([
  (value: ReturnType<typeof fixture>) => { value.request.payload.delta_currents_hat.PF1_pair = 1e-8; },
  (value: ReturnType<typeof fixture>) => { value.response.data.state_id = "0".repeat(64); },
  (value: ReturnType<typeof fixture>) => { value.response.data.currents_hat[0] = 999; },
  (value: ReturnType<typeof fixture>) => { value.response.provenance.physical_config_sha256 = "0".repeat(64); },
  (value: ReturnType<typeof fixture>) => { value.response.artifacts[0].sha256 = "0".repeat(64); },
])("GEQDSK identity mutation fails closed", (mutate) => {
  const value = fixture();
  mutate(value);
  expect(() => exactGEQDSKFromJob(value.completed, value.request, interactive, exactResponse())).toThrow();
});
