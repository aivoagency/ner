/**
 * NER-like Q&A Engine in JavaScript
 * Extracts entities and answers questions based on dataset
 */

export class FAQEngine {
  constructor() {
    this.faqs = [
      {
        id: 1,
        job: 'engineer',
        jobTitle: 'Engineer',
        salary: '10000',
        currency: 'USD',
        period: 'per month',
        fact: 'The salary of an engineer is $10000 per month',
        aliases: ['engineer', 'engineers'],
      },
      {
        id: 2,
        job: 'nurse',
        jobTitle: 'Nurse',
        salary: '5000',
        currency: 'USD',
        period: 'per month',
        fact: 'The average salary of a nurse is $5000 per month',
        aliases: ['nurse', 'nurses'],
      },
      {
        id: 3,
        job: 'driver',
        jobTitle: 'Driver',
        salary: '12000',
        currency: 'USD',
        period: 'per month',
        fact: 'The salary of a driver is $12000 per month',
        aliases: ['driver', 'drivers'],
      },
      {
        id: 4,
        job: 'doctor',
        jobTitle: 'Doctor',
        salary: '15000',
        currency: 'USD',
        period: 'per month',
        fact: 'The salary of a doctor is $15000 per month',
        aliases: ['doctor', 'doctors', 'physician'],
      },
      {
        id: 5,
        job: 'teacher',
        jobTitle: 'Teacher',
        salary: '4000',
        currency: 'USD',
        period: 'per month',
        fact: 'The salary of a teacher is $4000 per month',
        aliases: ['teacher', 'teachers', 'instructor'],
      },
      {
        id: 6,
        job: 'manager',
        jobTitle: 'Manager',
        salary: '8000',
        currency: 'USD',
        period: 'per month',
        fact: 'The salary of a manager is $8000 per month',
        aliases: ['manager', 'managers'],
      },
      {
        id: 7,
        job: 'designer',
        jobTitle: 'Designer',
        salary: '6000',
        currency: 'USD',
        period: 'per month',
        fact: 'The salary of a designer is $6000 per month',
        aliases: ['designer', 'designers', 'ux designer'],
      },
      {
        id: 8,
        job: 'developer',
        jobTitle: 'Developer',
        salary: '11000',
        currency: 'USD',
        period: 'per month',
        fact: 'The salary of a developer is $11000 per month',
        aliases: ['developer', 'developers', 'programmer', 'coder'],
      },
      {
        id: 9,
        job: 'accountant',
        jobTitle: 'Accountant',
        salary: '5500',
        currency: 'USD',
        period: 'per month',
        fact: 'The salary of an accountant is $5500 per month',
        aliases: ['accountant', 'accountants'],
      },
      {
        id: 10,
        job: 'chef',
        jobTitle: 'Chef',
        salary: '4500',
        currency: 'USD',
        period: 'per month',
        fact: 'The salary of a chef is $4500 per month',
        aliases: ['chef', 'chefs', 'cook'],
      },
    ];

    this.salaryKeywords = [
      'salary',
      'wage',
      'income',
      'earn',
      'make',
      'pay',
      'compensation',
      'hourly',
      'monthly',
      'monthly salary',
      'how much',
      'how much do',
      'how much does',
      'what is',
      'what are',
    ];

    this.nextId = 11;
    this.loadFaqsFromStorage();
  }

  /**
   * Extract entities from text (job and keywords)
   */
  extractEntities(text) {
    const textLower = text.toLowerCase();
    let foundJob = null;
    let foundKeywords = [];

    // Find job
    for (const faq of this.faqs) {
      for (const alias of faq.aliases) {
        if (textLower.includes(alias)) {
          foundJob = faq.job;
          break;
        }
      }
      if (foundJob) break;
    }

    // Find salary keywords
    for (const keyword of this.salaryKeywords) {
      if (textLower.includes(keyword)) {
        foundKeywords.push(keyword);
      }
    }

    return { job: foundJob, keywords: foundKeywords };
  }

  /**
   * Check if question is about salary
   */
  isSalaryQuestion(text) {
    const { keywords } = this.extractEntities(text);
    return keywords.length > 0;
  }

  /**
   * Answer a question
   */
  answerQuestion(question) {
    const { job, keywords } = this.extractEntities(question);

    if (!this.isSalaryQuestion(question)) {
      return {
        success: false,
        answer: '❌ I can only answer questions about salaries. Please ask about salary information.',
        alternatives: [],
      };
    }

    if (!job) {
      const availableJobs = this.faqs.map(f => f.jobTitle).join(', ');
      return {
        success: false,
        answer: `❌ I didn't understand which profession you're asking about. Available: ${availableJobs}`,
        alternatives: [],
      };
    }

    const faq = this.faqs.find(f => f.job === job);
    if (!faq) {
      return {
        success: false,
        answer: `❌ I don't have information about ${job} in my database.`,
        alternatives: [],
      };
    }

    return {
      success: true,
      answer: faq.fact,
      alternatives: this.getVariations(faq),
      job: job,
      faq: faq,
    };
  }

  /**
   * Get response variations
   */
  getVariations(faq) {
    return [
      `According to our records, a ${faq.jobTitle} earns $${faq.salary} ${faq.currency} monthly.`,
      `A ${faq.jobTitle} makes about $${faq.salary} a month.`,
      `$${faq.salary}/${faq.period.split(' ')[1]}`,
      `The monthly compensation for a ${faq.jobTitle} is $${faq.salary} ${faq.currency}.`,
      `${faq.jobTitle}s typically earn $${faq.salary} per month.`,
    ];
  }

  /**
   * Add a new FAQ
   */
  addFaq(jobTitle, salary, currency = 'USD', period = 'per month') {
    const job = jobTitle.toLowerCase().replace(/\s+/g, '');
    const aliases = [job, job + 's'];

    const newFaq = {
      id: this.nextId++,
      job,
      jobTitle,
      salary,
      currency,
      period,
      fact: `The salary of a ${job} is $${salary} ${currency} ${period}`,
      aliases,
    };

    this.faqs.push(newFaq);
    this.saveFaqsToStorage();
    return newFaq;
  }

  /**
   * Delete an FAQ
   */
  deleteFaq(id) {
    this.faqs = this.faqs.filter(f => f.id !== id);
    this.saveFaqsToStorage();
  }

  /**
   * Update an FAQ
   */
  updateFaq(id, jobTitle, salary, currency, period) {
    const faq = this.faqs.find(f => f.id === id);
    if (faq) {
      faq.jobTitle = jobTitle;
      faq.salary = salary;
      faq.currency = currency;
      faq.period = period;
      faq.fact = `The salary of a ${faq.job} is $${salary} ${currency} ${period}`;
      this.saveFaqsToStorage();
    }
    return faq;
  }

  /**
   * Get all FAQs
   */
  getAllFaqs() {
    return this.faqs;
  }

  /**
   * Save FAQs to localStorage
   */
  saveFaqsToStorage() {
    localStorage.setItem('faqs', JSON.stringify(this.faqs));
    localStorage.setItem('nextId', this.nextId.toString());
  }

  /**
   * Load FAQs from localStorage
   */
  loadFaqsFromStorage() {
    const stored = localStorage.getItem('faqs');
    if (stored) {
      this.faqs = JSON.parse(stored);
    }
    const storedNextId = localStorage.getItem('nextId');
    if (storedNextId) {
      this.nextId = parseInt(storedNextId);
    }
  }
}

// Export singleton instance
export const faqEngine = new FAQEngine();
