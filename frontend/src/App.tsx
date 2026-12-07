import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { EntryGateway } from "./pages/auth/EntryGateway";
import { InternalLogin } from "./pages/auth/InternalLogin";
import { PartnerLogin } from "./pages/auth/PartnerLogin";
import { BagzinhoDiagnosticPage } from "./pages/onboarding/BagzinhoDiagnosticPage";
import { InternalBackofficeLayout } from "./pages/internal/InternalBackofficeLayout";
import { PartnerPortalLayout } from "./pages/partner/PartnerPortalLayout";

export function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<EntryGateway />} />
        <Route path="/diagnostico" element={<BagzinhoDiagnosticPage />} />
        <Route path="/parceiro/login" element={<PartnerLogin />} />
        <Route path="/parceiro" element={<PartnerPortalLayout />} />
        <Route path="/interno/login" element={<InternalLogin />} />
        <Route path="/interno" element={<InternalBackofficeLayout />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
