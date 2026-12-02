import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AuthProvider } from "../context/AuthContext.jsx";
import Login from "../pages/Login.jsx";

const user = { id: 1, email: "a@example.com", name: "A", role: "user", brand_name: "", brand_color: "#4f46e5" };

function setup(fetchImpl) {
  global.fetch = vi.fn(fetchImpl);
  render(
    <MemoryRouter initialEntries={["/login"]}>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/" element={<p>HOME PAGE</p>} />
        </Routes>
      </AuthProvider>
    </MemoryRouter>
  );
}
const res = (status, body) => Promise.resolve({ status, ok: status < 400, json: async () => body });
afterEach(() => vi.restoreAllMocks());

describe("Login page", () => {
  it("shows an error for wrong credentials", async () => {
    setup((url) => (url.endsWith("/me") ? res(401, { detail: "Not authenticated" }) : res(401, { detail: "Incorrect email or password" })));
    await userEvent.type(await screen.findByLabelText("Email"), "a@example.com");
    await userEvent.type(screen.getByLabelText("Password"), "wrong");
    await userEvent.click(screen.getByRole("button", { name: "Log in" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Incorrect email or password");
  });

  it("goes to the dashboard after a successful login", async () => {
    setup((url) => (url.endsWith("/me") ? res(401, { detail: "no" }) : res(200, user)));
    await userEvent.type(await screen.findByLabelText("Email"), "a@example.com");
    await userEvent.type(screen.getByLabelText("Password"), "Password123");
    await userEvent.click(screen.getByRole("button", { name: "Log in" }));
    await waitFor(() => expect(screen.getByText("HOME PAGE")).toBeInTheDocument());
  });
});
