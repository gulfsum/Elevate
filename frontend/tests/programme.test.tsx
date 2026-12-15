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
    const links = screen.getAllByRole("link");
    expect(links).toHaveLength(1);   // one action only
    expect(screen.getByRole("link", { name: /^Continue$/ }).getAttribute("href")).toBe("/programmes/session?id=p1&week=2&day=1");
  });
  it("says where you left off when a session was started", () => {
    render(<ProgrammeCard p={{ ...base, state: "next", session: { ...session, status: "in_progress" } }} />);
    expect(screen.getByText("Partway through")).toBeTruthy();
    expect(screen.getByRole("link", { name: /Continue session/ })).toBeTruthy();
  });
  it("acknowledges a finished session without pressure", () => {
    render(<ProgrammeCard p={{ ...base, completed_sessions: 4, total_sessions: 24, state: "done_today" }} />);
    expect(screen.getByText("Today’s session is complete.")).toBeTruthy();
    expect(screen.queryByRole("link", { name: /^Continue/ })).toBeNull();
    expect(screen.getByRole("link", { name: "View your programme" }).getAttribute("href")).toBe("/programmes");
  });
});
