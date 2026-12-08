import { describe, expect, it } from "vitest";
import { buildQuery, formatMoney, labelize } from "./query.js";

describe("buildQuery", () => {
  it("returns an empty string when there are no usable params", () => {
    expect(buildQuery({ search: "", status: undefined, page: null })).toBe("");
  });

  it("encodes non-empty params and keeps zero values", () => {
    expect(buildQuery({ search: "oak court", page: 2, overdue: 0 })).toBe("?search=oak+court&page=2&overdue=0");
  });
});

describe("formatMoney", () => {
  it("formats numbers and numeric strings with two decimals", () => {
    expect(formatMoney("1200")).toMatch(/1,?200\.00/);
    expect(formatMoney(undefined)).toMatch(/0\.00/);
  });
});

describe("labelize", () => {
  it("turns snake_case values into readable labels", () => {
    expect(labelize("in_progress")).toBe("In Progress");
    expect(labelize("")).toBe("");
  });
});
