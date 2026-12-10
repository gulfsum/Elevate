import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MoodCard } from "@/components/today";
import { ThemePicker } from "@/components/ThemePicker";
import { Sheet } from "@/components/ui";

describe("Daily check-in (Home)", () => {
  it("asks once: shows five labelled choices when there's no check-in today", () => {
    render(<MoodCard checkin={null} onDone={() => {}} />);
    expect(screen.getByRole("heading", { name: "How are you feeling today?" })).toBeTruthy();
    expect(screen.getAllByRole("radio").map((r) => r.textContent)).toEqual(["😊Great", "🙂Good", "😐Okay", "😔Low", "😣Hard"]);
  });
  it("folds to one line once done today, with a way to change it", async () => {
    render(<MoodCard checkin={{ feeling: "good", response: "Glad to hear it." }} onDone={() => {}} />);
    expect(screen.queryAllByRole("radio")).toHaveLength(0);
    expect(screen.getByText(/Today you.re feeling/)).toBeTruthy();
    await userEvent.click(screen.getByRole("button", { name: "Change" }));
    expect(screen.getAllByRole("radio")).toHaveLength(5);
  });
});

describe("Appearance", () => {
  it("defaults to light and switches to dark", async () => {
    render(<ThemePicker />);
    expect(screen.getByRole("radio", { name: "Light" })).toHaveAttribute("aria-checked", "true");
    await userEvent.click(screen.getByRole("radio", { name: "Dark" }));
    expect(document.documentElement.dataset.theme).toBe("dark");
    expect(localStorage.getItem("eunoia-theme")).toBe("dark");
    await userEvent.click(screen.getByRole("radio", { name: "Light" }));
    expect(document.documentElement.dataset.theme).toBe("light");
  });
});

describe("Sheet", () => {
  it("is a labelled dialog that closes with Escape", async () => {
    const onClose = vi.fn();
    render(<Sheet open title="Past chats" onClose={onClose}><p>list</p></Sheet>);
    expect(screen.getByRole("dialog", { name: "Past chats" })).toBeTruthy();
    await userEvent.keyboard("{Escape}");
    expect(onClose).toHaveBeenCalled();
  });
});
