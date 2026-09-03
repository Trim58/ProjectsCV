import "dotenv/config";
import cors from "cors";
import express from "express";
import { prisma } from "./lib/prisma.js";
import { requireAuth } from "./middleware/auth.js";
import { authRouter } from "./routes/auth.js";
import { dashboardRouter } from "./routes/dashboard.js";
import { metricsRouter } from "./routes/metrics.js";

const app = express();
const port = Number(process.env.PORT) || 4000;

app.use(cors({ origin: "http://localhost:5173" }));
app.use(express.json());

app.get("/api/health", async (_req, res) => {
  try {
    await prisma.$queryRaw`SELECT 1`;
    res.json({ ok: true, db: true });
  } catch {
    res.status(503).json({ ok: false, db: false });
  }
});

app.use("/api/auth", authRouter);
app.use("/api/metrics", requireAuth, metricsRouter);
app.use("/api/dashboard", requireAuth, dashboardRouter);

app.use((err: Error, _req: express.Request, res: express.Response, _next: express.NextFunction) => {
  const status = "status" in err && typeof err.status === "number" ? err.status : 500;
  if (status >= 500) {
    console.error(err);
  }
  res.status(status).json({ error: status === 400 ? "Invalid request body" : "Internal server error" });
});

app.listen(port, () => {
  console.log(`Pulseboard API on http://localhost:${port}`);
});
