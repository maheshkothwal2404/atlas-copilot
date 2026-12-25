import AppLayout from "../components/layout/AppLayout";
import Button from "../components/ui/Button";
import Badge from "../components/ui/Badge";
import Card from "../components/ui/Card";

export default function Dashboard() {
  return (
    <AppLayout>
      <h1 className="text-2xl font-bold mb-6">
        Dashboard
      </h1>

      <div className="grid grid-cols-3 gap-6">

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
        <Button onClick={() => alert("Welcome to Atlas Copilot!")}>
          Get Started
        </Button>
      </div>
    </AppLayout>
  );
}