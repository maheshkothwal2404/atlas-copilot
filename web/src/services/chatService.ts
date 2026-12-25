export async function sendChatMessage(
  message: string,
): Promise<string> {

  // Simulate API delay
  await new Promise((resolve) =>
    setTimeout(resolve, 1500),
  );

  // Simulated AI response
  return `Atlas Copilot received your message: ${message}`;
}