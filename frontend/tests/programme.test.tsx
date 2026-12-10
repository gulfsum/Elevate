import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { ProgrammeCard } from "@/components/today";

const session = { week: 2, day: 1, title: "Recognising negative self-talk", type: "Short lesson", minutes_label: "10–15 minutes", status: "available" };
const base = { programme_id: "p1", title: "Building healthier self-esteem", week: 2, length_weeks: 8, percent: 12, session };

describe("ProgrammeCard (Home)", () => {
  it("explains how to find a programme when there is none", () => {
    render(<ProgrammeCard p={{ state: "none" }} />);
    expect(screen.getByText("Let’s find a starting point.")).toBeTruthy();
    expect(screen.getByRole("link", { name: /Explore programmes/ }).getAttribute("href")).toBe("/programmes");
  });
  it("makes the next session the main action, linked to the real session", () => {
    render(<ProgrammeCard p={{ ...base, state: "next" }} />);
    expect(screen.getByText("Week 2 of 8")).toBeTruthy();
    expect(screen.getByText(session.title)).toBeTruthy();
    expect(screen.getByRole("link", { name: /Continue programme/ }).getAttribute("href")).toBe("/programmes/session?id=p1&week=2&day=1");
  });
  it("says where you left off when a session was started", () => {
    render(<ProgrammeCard p={{ ...base, state: "next", session: { ...session, status: "in_progress" } }} />);
    expect(screen.getByRole("link", { name: /Continue where you left off/ })).toBeTruthy();
  });
  it("acknowledges a finished session without pressure", () => {
    render(<ProgrammeCard p={{ ...base, state: "done_today" }} />);
    expect(screen.getByText("You’ve completed today’s session.")).toBeTruthy();
    expect(screen.queryByRole("link", { name: /Continue programme/ })).toBeNull();
  });
});
