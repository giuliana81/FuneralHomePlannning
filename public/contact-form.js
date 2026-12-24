// Read the form and prepare a message without transmitting personal data.
const contactForm = document.getElementById("contact-form");
contactForm.addEventListener("submit", (event) => {
  event.preventDefault();
  const data = new FormData(contactForm);
  const preview = document.getElementById("contact-preview");
  preview.value = `Name: ${data.get("fullName")}\nEmail: ${data.get("email")}\nTopic: ${data.get("topic")}\n\n${data.get("message")}`;
  preview.hidden = false;
  document.getElementById("contact-status").textContent = "Your message is ready to copy. It has not been sent.";
});
