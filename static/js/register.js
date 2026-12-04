const masterInput = document.getElementById("master-password");
const bar = document.getElementById("strength-bar");
const label = document.getElementById("strength-label");

masterInput?.addEventListener("input", () => {
  const value = masterInput.value;
  let score = 0;
  if (value.length >= 10) score++;
  if (/[A-Z]/.test(value)) score++;
  if (/[a-z]/.test(value)) score++;
  if (/\d/.test(value)) score++;
  if (/[^A-Za-z0-9]/.test(value)) score++;
  bar.style.width = `${score * 20}%`;
  label.textContent = score <= 2 ? "Weak password" : score <= 3 ? "Medium password" : "Strong password";
});
