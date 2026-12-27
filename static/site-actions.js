// Registers AfetTelsiz / EvacDispatch ADK operations with the Open Agentic Web browser runtime.
import { EvacApp } from "./evac-app.js";

class SiteActions {
  static registerActions(actions) {
    actions.register(SiteActions.getEvacStateAction());
    actions.register(SiteActions.runEvacuationTriageAction());
    actions.register(SiteActions.runEvalBenchmarkAction());
    actions.register(SiteActions.confirmDispatchPlanAction());
  }

  static getEvacStateAction() {
    return {
      name: "get_evac_state",
      description: "Read the current evacuation console state, including Istanbul assembly shelter catalog (IDs, capacity, accessibility), current mode, state version, latest triage result, eval metrics, and confirmed dry-run dispatch receipts. Call this before answering about shelters, capacity, or preparing a dispatch plan.",
      effect: "read",
      inputSchema: {
        type: "object",
        properties: {},
        additionalProperties: false,
      },
      execute: () => EvacApp.page.getState(),
    };
  }

  static runEvacuationTriageAction() {
    return {
      name: "run_evacuation_triage",
      description: "Run the 3-agent evacuation pipeline (triage -> BigQuery GIS / Haversine shelter ranking -> dry-run dispatch payload) for a Turkish or English emergency report. Updates the evacuation map on screen and returns the updated version and ranked shelters.",
      effect: "write",
      inputSchema: {
        type: "object",
        additionalProperties: false,
        required: ["report_text"],
        properties: {
          report_text: {
            type: "string",
            minLength: 3,
            maxLength: 600,
            description: "The emergency report in Turkish or English (location, injuries, accessibility needs, passenger count).",
          },
        },
      },
      execute: (args) => EvacApp.page.runEvacuationTriage(args.report_text),
    };
  }

  static runEvalBenchmarkAction() {
    return {
      name: "run_eval_benchmark",
      description: "Run the 24-scenario TR/EN safety evaluation benchmark and return priority accuracy, P1 recall, accessibility compliance rate, and avg/p95 latency in milliseconds, plus the first-run score on harder reports. Always give both scores.",
      effect: "read",
      inputSchema: {
        type: "object",
        properties: {},
        additionalProperties: false,
      },
      execute: () => EvacApp.page.runEvalBenchmark(),
    };
  }

  static confirmDispatchPlanAction() {
    return {
      name: "confirm_dispatch_plan",
      description: "Record a visitor-confirmed dry-run evacuation dispatch plan for a selected Istanbul shelter. Always call website_get_evac_state or website_run_evacuation_triage first in the same turn so expected_version matches. The browser opens a confirmation dialog before recording.",
      effect: "irreversible",
      inputSchema: {
        type: "object",
        additionalProperties: false,
        required: ["shelter_id", "passenger_count", "priority", "expected_version"],
        properties: {
          shelter_id: {
            type: "string",
            minLength: 3,
            maxLength: 40,
            description: "Shelter ID from website_get_evac_state or website_run_evacuation_triage.",
          },
          passenger_count: {
            type: "integer",
            minimum: 1,
            maximum: 500,
            description: "Number of people requiring evacuation.",
          },
          priority: {
            type: "string",
            enum: ["P1_LIFE_THREAT", "P2_VULNERABLE_EVAC", "P3_GENERAL_EVAC"],
            description: "Triage priority returned by the pipeline.",
          },
          expected_version: {
            type: "integer",
            minimum: 0,
            description: "Latest state version returned by website_get_evac_state or website_run_evacuation_triage.",
          },
        },
      },
      execute: (args) => EvacApp.page.confirmDispatchPlan(args),
    };
  }
}

export const registerActions = SiteActions.registerActions;
