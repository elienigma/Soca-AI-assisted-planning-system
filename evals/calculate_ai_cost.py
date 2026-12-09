import json
from pathlib import Path


RESULTS = Path("results")

INPUT_PRICE_PER_MILLION = 0.40
OUTPUT_PRICE_PER_MILLION = 1.60

USD_TO_MYR = 4.50
WORKING_DAYS = 25

PRICING_SOURCE = "https://platform.openai.com/pricing/"


def calculate_cost(input_tokens, output_tokens):

    return (
        input_tokens
        * INPUT_PRICE_PER_MILLION
        / 1_000_000
        +
        output_tokens
        * OUTPUT_PRICE_PER_MILLION
        / 1_000_000
    )


def main():

    evaluation = json.loads(
        (RESULTS / "ai_evaluation.json").read_text(
            encoding="utf-8-sig"
        )
    )

    cases = evaluation["total_cases"]

    input_tokens = evaluation["total_input_tokens"]
    output_tokens = evaluation["total_output_tokens"]

    avg_input = input_tokens / cases
    avg_output = output_tokens / cases

    evaluation_cost = calculate_cost(
        input_tokens,
        output_tokens,
    )

    cost_per_request = calculate_cost(
        avg_input,
        avg_output,
    )

    workloads = []

    for name, requests_per_day in [
        ("light", 10),
        ("normal", 50),
        ("moderate", 100),
        ("heavy", 200),
        ("stress", 1000),
    ]:

        daily_input = avg_input * requests_per_day
        daily_output = avg_output * requests_per_day

        daily_cost = calculate_cost(
            daily_input,
            daily_output,
        )

        monthly_cost = daily_cost * WORKING_DAYS

        workloads.append({
            "workload": name,
            "requests_per_day": requests_per_day,
            "requests_per_month":
                requests_per_day * WORKING_DAYS,

            "daily_input_tokens":
                round(daily_input, 2),

            "daily_output_tokens":
                round(daily_output, 2),

            "monthly_input_tokens":
                round(daily_input * WORKING_DAYS, 2),

            "monthly_output_tokens":
                round(daily_output * WORKING_DAYS, 2),

            "daily_cost_usd":
                round(daily_cost, 8),

            "daily_cost_myr":
                round(daily_cost * USD_TO_MYR, 8),

            "monthly_cost_usd":
                round(monthly_cost, 8),

            "monthly_cost_myr":
                round(monthly_cost * USD_TO_MYR, 8),
        })

    report = {
        "evaluation": "ai_operating_cost_analysis",

        "model": "gpt-4.1-mini",

        "pricing_assumptions": {
            "input_usd_per_million":
                INPUT_PRICE_PER_MILLION,

            "output_usd_per_million":
                OUTPUT_PRICE_PER_MILLION,

            "usd_to_myr": USD_TO_MYR,

            "working_days_per_month":
                WORKING_DAYS,

            "pricing_reference": PRICING_SOURCE,

            "pricing_verified": False,
        },

        "measured_usage": {
            "evaluated_requests": cases,

            "total_input_tokens": input_tokens,

            "total_output_tokens": output_tokens,

            "total_tokens":
                input_tokens + output_tokens,

            "average_input_tokens":
                round(avg_input, 4),

            "average_output_tokens":
                round(avg_output, 4),

            "average_total_tokens":
                round(avg_input + avg_output, 4),

            "average_latency_seconds":
                evaluation["average_latency_seconds"],
        },

        "estimated_evaluation_cost": {
            "usd": round(evaluation_cost, 8),

            "myr": round(
                evaluation_cost * USD_TO_MYR, 8
            ),
        },

        "estimated_cost_per_request": {
            "usd": round(cost_per_request, 8),

            "myr": round(
                cost_per_request * USD_TO_MYR, 8
            ),
        },

        "workload_projections": workloads,

        "limitations": [
            "Token usage measured from 15 live requests.",
            "API prices and exchange rate are assumptions.",
            "Daily request volumes are hypothetical.",
            "Monthly operation assumes 25 working days.",
            "Cached input discounts are excluded.",
            "Additional retries may increase actual cost.",
            "Hosting, electricity and taxes are excluded.",
            "Production optimization runs without LLM calls.",
            "Projected costs are not actual billing records.",
        ],
    }

    destination = RESULTS / "ai_cost_analysis.json"

    destination.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print("\nAI OPERATING COST ANALYSIS")

    print(f"Model: {report['model']}")
    print(f"Measured requests: {cases}")

    print(
        f"Average tokens per request: "
        f"{avg_input + avg_output:.2f}"
    )

    print(
        f"Evaluation cost: "
        f"RM {evaluation_cost * USD_TO_MYR:.6f}"
    )

    print(
        f"Cost per request: "
        f"RM {cost_per_request * USD_TO_MYR:.6f}"
    )

    print("\nWORKLOAD PROJECTIONS")

    for workload in workloads:

        print(
            f"{workload['workload'].upper():10} | "
            f"{workload['requests_per_day']:4} "
            f"requests/day | "
            f"Daily RM "
            f"{workload['daily_cost_myr']:.4f} | "
            f"Monthly RM "
            f"{workload['monthly_cost_myr']:.4f}"
        )

    print(f"\nSaved to: {destination}")


if __name__ == "__main__":
    main()