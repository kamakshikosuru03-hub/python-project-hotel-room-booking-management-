async function apiRequest(path, options = {}) {
  const requestOptions = { headers: { "Content-Type": "application/json" }, ...options };
  try {
    const response = await fetch(path, requestOptions);
    let payload;
    try {
      payload = await response.json();
    } catch (error) {
      throw new Error("The server returned an invalid response.");
    }
    if (!response.ok || !payload.ok) {
      throw new Error(payload.error || "The request could not be completed.");
    }
    return payload;
  } catch (error) {
    if (error instanceof TypeError) {
      throw new Error("Unable to reach the server. Check that it is running.");
    }
    throw error;
  }
}
