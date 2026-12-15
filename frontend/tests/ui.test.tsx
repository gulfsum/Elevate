import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Scale, Chip, Button } from "@/components/ui";
import { SafetyPanel } from "@/components/SafetyPanel";

const resources = {
  country: "AE",
  emergency: [{ name: "Police / emergency", phone: "999" }],
  support: [{ name: "Support line", phone: "800 4673" }],
  international: [{ name: "Find a Helpline", url: "https://findahelpline.com" }],
  disclaimer: "Numbers must be verified.",
};

describe("Scale", () => {
  it("exposes 10 labelled radio options and reports the choice", async () => {
    const onChange = vi.fn();
    render(<Scale label="Mood" name="mood" value={null} onChange={onChange} low="Low" high="High" />);
    const radios = screen.getAllByRole("radio");
    expect(radios).toHaveLength(10);
    await userEvent.click(screen.getByLabelText("Mood 7 of 10"));
    expect(onChange).toHaveBeenCalledWith(7);
  });
});

describe("Chip and Button", () => {
  it("chip reflects pressed state", () => {
    render(<Chip selected onClick={() => {}}>Anxiety</Chip>);
    expect(screen.getByRole("button", { name: "Anxiety" })).toHaveAttribute("aria-pressed", "true");
  });
  it("disabled button does not fire", async () => {
    const fn = vi.fn();
    render(<Button disabled onClick={fn}>Save</Button>);
    await userEvent.click(screen.getByRole("button", { name: "Save" }));
    expect(fn).not.toHaveBeenCalled();
  });
});

describe("SafetyPanel", () => {
  it("urgent level renders an alert with tappable phone links and no dismiss", () => {
    render(<SafetyPanel safety={{ level: "urgent", message: "Please reach out now.", resources } as any} onDismiss={() => {}} />);
    expect(screen.getByRole("alertdialog")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "999" })).toHaveAttribute("href", "tel:999");
    expect(screen.getByRole("link", { name: "800 4673" })).toHaveAttribute("href", "tel:8004673");
    expect(screen.queryByRole("button", { name: "Dismiss" })).toBeNull();
  });
  it("elevated level can be dismissed", () => {
    render(<SafetyPanel safety={{ level: "elevated", message: "Support is here.", resources } as any} onDismiss={() => {}} />);
    expect(screen.getByRole("button", { name: "Dismiss" })).toBeInTheDocument();
  });
  it("check_in level is a gentle inline note linking to help", () => {
    render(<SafetyPanel safety={{ level: "check_in", message: "How are you holding up?", resources } as any} />);
    expect(screen.getByRole("link", { name: "Support options" })).toHaveAttribute("href", "/help");
  });
});
