export const SAMPLE_INCIDENTS = [
  {
    label: "Demo 1: API Gateway 504 Timeout",
    title: "Payment API 504 Gateway Timeout under load",
    category: "API",
    severity: "High",
    description:
      "Checkout requests are timing out after 30s during peak traffic. Downstream payment-service is slow to respond.",
    error_message:
      "2026-12-16T08:12:04Z ERROR [api-gateway] upstream timed out (110: Connection timed out) while reading response header from upstream, client: 10.0.4.22, upstream: http://payment-service:8080/v1/charge",
  },
  {
    label: "Demo 2: Similar API Timeout (Tests Hindsight Recall)",
    title: "Order Service 504 Timeout calling Payment Endpoint",
    category: "API",
    severity: "High",
    description:
      "Order confirmation is failing with 504 Gateway Timeout when calling the payment microservice.",
    error_message:
      "2026-12-16T08:45:19Z ERROR [order-service] HttpTimeoutException: Read timed out after 30000ms calling http://payment-service:8080/v1/charge (HTTP 504)",
  },
  {
    label: "Demo 3: PostgreSQL Connection Pool Exhausted",
    title: "Database connection pool exhausted in Auth Service",
    category: "Database",
    severity: "Critical",
    description:
      "Users cannot log in. Auth service logs show it cannot acquire a DB connection.",
    error_message:
      "sqlalchemy.exc.TimeoutError: QueuePool limit of size 10 overflow 20 reached, connection timed out, timeout 30.00",
  },
];
