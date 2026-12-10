import { beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ProgrammeCard } from "@/components/today";
import { AdaptiveNote, ReviewBadge } from "@/components/healing";

const FLOW = {
  key: "racing_thoughts", label: "My thoughts won't stop",
  steps: [
    { type: "text", title: "A busy mind", text: "Let's give them somewhere to go." },
    { type: "write", title: "Empty your head (optional)", prompt: "Not saved.", optional: true },
    { type: "end", title: "Your thoughts can wait", text: "Come back any time." },
  ],
};
const api = vi.hoisted(() => ({ get: vi.fn(), post: vi.fn() }));
vi.mock("@/lib/api", () => ({ get: api.get, post: api.post, ApiError: class extends Error {} }));
vi.mock("@/lib/auth", () => ({ useAuth: () => ({ user: null }) }));

const session = { week: 1, day: 1, title: "The voice in your head", type: "Core session", minutes_label: "about 12 minutes", status: "available" };

describe("Home card with the adaptive engine", () => {
  it("offers the shorter version without adding anything", () => {
    render(<ProgrammeCard p={{ state: "next", programme_id: "p1", title: "Finding Yourself Again", week: 1, length_weeks: 6, session,
      adaptive: { action: "offer_short", variant: "short", message: "A shorter version is ready." } }} />);
    expect(screen.getByText("A shorter version is ready.")).toBeTruthy();
    expect(screen.getByRole("link", { name: "Start the shorter version" }).getAttribute("href")).toContain("variant=short");
  });
  it("explains the free week without hiding progress", () => {
    render(<ProgrammeCard p={{ state: "upgrade", programme_id: "p1", title: "Finding Your Calm", week: 1, length_weeks: 6 }} />);
    expect(screen.getByText("You’ve finished week 1.")).toBeTruthy();
    expect(screen.getByText(/Everything you’ve done is kept/)).toBeTruthy();
  });
});

describe("Adaptive note", () => {
  it("suggests a pause with real support, never more content", () => {
    render(<AdaptiveNote a={{ action: "suggest_pause", message: "It's okay to pause.", offer_professional: true }} onPause={() => {}} />);
    expect(screen.getByRole("button", { name: "Pause my programme" })).toBeTruthy();
    expect(screen.getByRole("link", { name: "Find support" }).getAttribute("href")).toBe("/help");
  });
  it("shows nothing when there is nothing to adapt", () => {
    const { container } = render(<AdaptiveNote a={{ action: "continue" }} />);
    expect(container.textContent).toBe("");
  });
});

describe("Review status", () => {
  it("never shows draft content as approved", () => {
    render(<ReviewBadge review={{ status: "pending_clinical_review" }} />);
    expect(screen.getByText("Draft, pending clinical review")).toBeTruthy();
  });
});

describe("I Need a Moment", () => {
  beforeEach(() => {
    api.get.mockImplementation(async (p: string) => {
      if (p === "/moment") return { question: "What would help you most right now?", options: [{ key: "racing_thoughts", label: "My thoughts won't stop" }], note: "Not an emergency service." };
      if (p.startsWith("/moment/")) return FLOW;
      return { country: "UAE", emergency: [{ name: "Police", phone: "999" }], support: [], international: [], disclaimer: "" };
    });
    api.post.mockReset();
  });
  it("keeps urgent help one tap away and lets you stop at any point", async () => {
    const { default: Moment } = await import("@/app/moment/page");
    render(<Moment />);
    expect(await screen.findByRole("heading", { name: "What would help you most right now?" })).toBeTruthy();
    expect(screen.getByRole("link", { name: "I might not be safe" }).getAttribute("href")).toBe("/help");
    await waitFor(() => expect(screen.getByRole("link", { name: "999" }).getAttribute("href")).toBe("tel:999"));
    await userEvent.click(screen.getByRole("button", { name: /My thoughts won't stop/ }));
    expect(await screen.findByRole("heading", { name: "A busy mind" })).toBeTruthy();
    expect(screen.getByRole("link", { name: "I might not be safe" })).toBeTruthy();   // still there inside the flow
    await userEvent.click(screen.getByRole("button", { name: "Stop" }));
    expect(await screen.findByRole("heading", { name: "What would help you most right now?" })).toBeTruthy();
  });
  it("checks typed words for danger and shows support instead of moving on", async () => {
    api.post.mockResolvedValue({ safety: { level: "urgent", kind: "crisis_response", categories: [], message: "Please reach out now.", pause_recommendations: true,
      resources: { country: "UAE", emergency: [{ name: "Police", phone: "999", verified: false }], support: [], international: [], disclaimer: "" } } });
    const { default: Moment } = await import("@/app/moment/page");
    render(<Moment />);
    await userEvent.click(await screen.findByRole("button", { name: /My thoughts won't stop/ }));
    await userEvent.click(await screen.findByRole("button", { name: "Next" }));
    await userEvent.type(screen.getByLabelText("Write it out"), "I can't keep myself safe");
    await userEvent.click(screen.getByRole("button", { name: "Next, or skip" }));
    expect(api.post).toHaveBeenCalledWith("/moment/check", { text: "I can't keep myself safe" });
    expect(await screen.findByText("Please reach out now.")).toBeTruthy();
    expect(screen.getByRole("heading", { name: "Empty your head (optional)" })).toBeTruthy();
  });
});
