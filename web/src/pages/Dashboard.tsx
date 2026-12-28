import { useNavigate } from "react-router-dom";

import Button from "../components/ui/Button";
import Badge from "../components/ui/Badge";
import Card from "../components/ui/Card";

export default function Dashboard() {
  const navigate = useNavigate();

  return (
    <section aria-labelledby="dashboard-title">
      <h1 id="dashboard-title" className="text-2xl font-bold mb-6">
        Dashboard
      </h1>

      <div className="grid gap-6 md:grid-cols-3">

        <Card title="Total Tickets">
          <p className="text-3xl font-bold">125</p>
        </Card>

        <Card title="Open Tickets">
          <p className="text-3xl font-bold">35</p>
        </Card>

        <Card title="Critical Tickets">
          <Badge label="Critical" status="danger" />
        </Card>

      </div>

      <div className="mt-6">
        <Button onClick={() => navigate("/chat")}>Open AI Assistant</Button>
      </div>
    </section>
  );
}