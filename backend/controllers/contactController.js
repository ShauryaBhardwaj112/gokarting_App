const Contact = require('../models/Contact');

// @desc    Handle Contact Form Submission
// @route   POST /api/contact
const handleContactForm = async (req, res) => {
  try {
    const { name, email, phone, message } = req.body;

    if (!name || !email || !message) {
      return res.status(400).json({ success: false, error: 'Please fill all required fields.' });
    }

    const newContact = await Contact.create({ name, email, phone, message });

    res.status(201).json({
      success: true,
      message: 'Thank you! Your message has been received successfully.',
      data: newContact
    });
  } catch (error) {
    res.status(500).json({ success: false, error: 'Server Error. Failed to save message.' });
  }
};

module.exports = { handleContactForm };