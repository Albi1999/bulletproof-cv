import { createBrowserRouter, Navigate, RouterProvider } from "react-router-dom";

import { Layout } from "./components/Layout";
import { ApplicationPage, ApplicationsPage } from "./pages/ApplicationsPage";
import { BasesPage } from "./pages/BasesPage";
import { ContextPage } from "./pages/ContextPage";
import { FactsPage } from "./pages/FactsPage";
import { ProfilePage } from "./pages/ProfilePage";
import { SettingsPage } from "./pages/SettingsPage";
import { TemplatesPage } from "./pages/TemplatesPage";

export const routes = [
  {
    element: <Layout />,
    children: [
      { path: "/", element: <Navigate to="/profile" replace /> },
      { path: "/profile", element: <ProfilePage /> },
      { path: "/context", element: <ContextPage /> },
      { path: "/facts", element: <FactsPage /> },
      { path: "/bases", element: <BasesPage /> },
      { path: "/applications", element: <ApplicationsPage /> },
      { path: "/applications/:name", element: <ApplicationPage /> },
      { path: "/templates", element: <TemplatesPage /> },
      { path: "/settings", element: <SettingsPage /> },
      { path: "*", element: <Navigate to="/profile" replace /> },
    ],
  },
];

const router = createBrowserRouter(routes);

export function App() {
  return <RouterProvider router={router} />;
}
