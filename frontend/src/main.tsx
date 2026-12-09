import { StrictMode } from "react"
import { createRoot } from "react-dom/client"
import { createBrowserRouter, RouterProvider } from "react-router"
import App from "@/App"
import Errorpage from "@/Errorpage"
import Create from "@/rfqs/Create"
import Details from "@/rfqs/Details"
import Listing from "@/rfqs/Listing"
import "@/globals.css"

const router = createBrowserRouter([
  { path: "/", element: <App />, errorElement: <Errorpage />,
    children: [ { index: true, element: <Listing /> },
      { path: "rfqs", children: [ { path: "new", element: <Create /> }, { path: ":id", element: <Details /> } ] },
    ],
  },
])

const root = document.getElementById("root")
if (root) createRoot(root).render(<StrictMode> <RouterProvider router={router} /> </StrictMode>)
