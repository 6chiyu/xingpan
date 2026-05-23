import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import NatalPage from "../app/natal/page";

describe("NatalPage", () => {
  beforeEach(() => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: string | URL) => {
        const url = String(input);

        if (url.includes("/api/v1/chart-reading")) {
          return {
            ok: true,
            json: async () => ({
              code: 0,
              data: {
                answer: "Test AI reading output",
                model: "deepseek-v4-flash",
                focus: "core",
                skill_bundle: {
                  name: "vedic-core",
                  path: "D:/skills/vedic-core",
                  mode: "deepseek",
                },
              },
            }),
          };
        }

        return {
          ok: true,
          json: async () => ({
            code: 0,
            data: {
              profile: {
                name: "Test User",
                birth_date: "1996-07-04",
                birth_time: "09:10:00",
                latitude: 31.2304,
                longitude: 121.4737,
                timezone_offset: 8,
              },
              chart: {
                lagna_sign: "Leo",
                moon_sign: "Capricorn",
                sun_sign: "Gemini",
                houses: [
                  {
                    house: 1,
                    sign: "Leo",
                    lord: "Sun",
                    nakshatra: "Magha",
                    pada: 4,
                    sign_degrees: 11.44,
                    bhava_bala: 613.581,
                    occupants: [],
                  },
                ],
                planets: [
                  {
                    planet: "Sun",
                    house: 11,
                    sign: "Gemini",
                    degrees: 5.12,
                    nakshatra: "Ardra",
                    pada: 2,
                    motion_type: "direct",
                    dignity: "friendly",
                    lordship_houses: [1],
                  },
                ],
                divisional_charts: [
                  {
                    chart_key: "d9",
                    label: "Navamsa relationship chart",
                    ascendant_sign: "Cancer",
                    source_house: 12,
                    focus: "Used to supplement relationship interpretation.",
                  },
                ],
              },
              panchanga: {
                nakshatra: "Dhanishta",
                tithi: "Krishna Chaturthi",
                yoga: "Priti",
                karana: "Bava",
                vaara: "Thursday",
              },
              dasha: {
                current: "Jupiter / Venus / Venus",
                mahadasha: {
                  name: "Jupiter",
                  start: "2018-04-14",
                  end: "2034-04-14",
                },
                antardasha: null,
                pratyantardasha: null,
              },
              meta: {
                engine: "jyotishganit",
                ayanamsa: "True Chitra Paksha (23.842°)",
                available_modules: [
                  "D1",
                  "Panchanga",
                  "Vimshottari Dasha",
                  "D9",
                ],
                report_scope: ["core"],
              },
            },
          }),
        };
      })
    );
  });

  afterEach(() => {
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
  });

  it("submits chart data and shows the AI reading area", async () => {
    const { container } = render(<NatalPage />);
    const inputs = Array.from(container.querySelectorAll("input"));

    expect(inputs).toHaveLength(7);

    fireEvent.change(inputs[0]!, { target: { value: "Test User" } });
    fireEvent.change(inputs[1]!, { target: { value: "Shanghai" } });
    fireEvent.change(inputs[2]!, { target: { value: "1996-07-04" } });
    fireEvent.change(inputs[3]!, { target: { value: "09:10" } });
    fireEvent.change(inputs[4]!, { target: { value: "31.2304" } });
    fireEvent.change(inputs[5]!, { target: { value: "121.4737" } });
    fireEvent.change(inputs[6]!, { target: { value: "8" } });

    const submitButton = container.querySelector('button[type="submit"]');

    expect(submitButton).not.toBeNull();
    fireEvent.click(submitButton!);

    await waitFor(() => {
      expect(fetch).toHaveBeenCalledWith(
        "http://127.0.0.1:8000/api/v1/birth-chart",
        expect.objectContaining({
          method: "POST",
          headers: { "Content-Type": "application/json" },
        })
      );
    });

    await waitFor(() => {
      expect(fetch).toHaveBeenCalledWith(
        "http://127.0.0.1:8000/api/v1/chart-reading",
        expect.objectContaining({
          method: "POST",
          headers: { "Content-Type": "application/json" },
        })
      );
    });

    expect(
      await screen.findByText("Jupiter / Venus / Venus")
    ).toBeInTheDocument();
    expect(screen.getByText("Dhanishta")).toBeInTheDocument();
    expect(
      await screen.findByText("Test AI reading output")
    ).toBeInTheDocument();
    expect(screen.getByText(/deepseek-v4-flash/)).toBeInTheDocument();
    expect(screen.getByText(/vedic-core/)).toBeInTheDocument();
    expect(
      screen
        .getAllByRole("link")
        .some((link) => link.getAttribute("href") === "/pricing")
    ).toBe(true);
  });
});
