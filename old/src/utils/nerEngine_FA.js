/**
 * موتور NER مبتنی بر جاوااسکریپت برای سیستم سؤال و جواب
 * Persian FAQ Q&A Engine
 */

export class FAQEngine {
  constructor() {
    this.faqs = [
      {
        id: 1,
        job: 'مهندس',
        jobTitle: 'مهندس',
        salary: '10000',
        currency: 'تومان',
        period: 'در ماه',
        fact: 'حقوق مهندس ۱۰۰۰۰ تومان در ماه است',
        aliases: ['مهندس', 'مهندسان'],
      },
      {
        id: 2,
        job: 'پرستار',
        jobTitle: 'پرستار',
        salary: '5000',
        currency: 'تومان',
        period: 'در ماه',
        fact: 'میانگین حقوق پرستار ۵۰۰۰ تومان در ماه است',
        aliases: ['پرستار', 'پرستاران'],
      },
      {
        id: 3,
        job: 'راننده',
        jobTitle: 'راننده',
        salary: '12000',
        currency: 'تومان',
        period: 'در ماه',
        fact: 'حقوق راننده ۱۲۰۰۰ تومان در ماه است',
        aliases: ['راننده', 'رانندگان'],
      },
      {
        id: 4,
        job: 'پزشک',
        jobTitle: 'پزشک',
        salary: '15000',
        currency: 'تومان',
        period: 'در ماه',
        fact: 'حقوق پزشک ۱۵۰۰۰ تومان در ماه است',
        aliases: ['پزشک', 'پزشکان', 'دکتر'],
      },
      {
        id: 5,
        job: 'معلم',
        jobTitle: 'معلم',
        salary: '4000',
        currency: 'تومان',
        period: 'در ماه',
        fact: 'حقوق معلم ۴۰۰۰ تومان در ماه است',
        aliases: ['معلم', 'معلمان', 'استاد'],
      },
      {
        id: 6,
        job: 'مدیر',
        jobTitle: 'مدیر',
        salary: '8000',
        currency: 'تومان',
        period: 'در ماه',
        fact: 'حقوق مدیر ۸۰۰۰ تومان در ماه است',
        aliases: ['مدیر', 'مدیران'],
      },
      {
        id: 7,
        job: 'طراح',
        jobTitle: 'طراح',
        salary: '6000',
        currency: 'تومان',
        period: 'در ماه',
        fact: 'حقوق طراح ۶۰۰۰ تومان در ماه است',
        aliases: ['طراح', 'طراحان', 'طراح گرافیک'],
      },
      {
        id: 8,
        job: 'برنامه‌نویس',
        jobTitle: 'برنامه‌نویس',
        salary: '11000',
        currency: 'تومان',
        period: 'در ماه',
        fact: 'حقوق برنامه‌نویس ۱۱۰۰۰ تومان در ماه است',
        aliases: ['برنامه‌نویس', 'برنامه‌نویسان', 'کدنویس'],
      },
      {
        id: 9,
        job: 'حسابدار',
        jobTitle: 'حسابدار',
        salary: '5500',
        currency: 'تومان',
        period: 'در ماه',
        fact: 'حقوق حسابدار ۵۵۰۰ تومان در ماه است',
        aliases: ['حسابدار', 'حسابداران'],
      },
      {
        id: 10,
        job: 'سرآشپز',
        jobTitle: 'سرآشپز',
        salary: '4500',
        currency: 'تومان',
        period: 'در ماه',
        fact: 'حقوق سرآشپز ۴۵۰۰ تومان در ماه است',
        aliases: ['سرآشپز', 'آشپز'],
      },
    ];

    this.salaryKeywords = [
      'حقوق',
      'دستمزد',
      'درآمد',
      'کسب',
      'پول',
      'پرداخت',
      'مزایا',
      'ماهانه',
      'چقدر',
    ];

    this.nextId = 11;
    this.loadFaqsFromStorage();
  }

  extractEntities(text) {
    const textLower = text.toLowerCase();
    let foundJob = null;
    let foundKeywords = [];

    for (const faq of this.faqs) {
      for (const alias of faq.aliases) {
        if (textLower.includes(alias)) {
          foundJob = faq.job;
          break;
        }
      }
      if (foundJob) break;
    }

    for (const keyword of this.salaryKeywords) {
      if (textLower.includes(keyword)) {
        foundKeywords.push(keyword);
      }
    }

    return { job: foundJob, keywords: foundKeywords };
  }

  isSalaryQuestion(text) {
    const { keywords } = this.extractEntities(text);
    return keywords.length > 0;
  }

  answerQuestion(question) {
    const { job, keywords } = this.extractEntities(question);

    if (!this.isSalaryQuestion(question)) {
      return {
        success: false,
        answer: '❌ من فقط می‌توانم به سؤالات مربوط به حقوق پاسخ دهم. لطفاً سؤالی درباره‌ی حقوق بپرسید.',
        alternatives: [],
      };
    }

    if (!job) {
      const availableJobs = this.faqs.map(f => f.jobTitle).join('، ');
      return {
        success: false,
        answer: `❌ متوجه نشدم کدام حرفه را می‌پرسید. گزینه‌های موجود: ${availableJobs}`,
        alternatives: [],
      };
    }

    const faq = this.faqs.find(f => f.job === job);
    if (!faq) {
      return {
        success: false,
        answer: `❌ اطلاعات ${job} در پایگاه داده ندارم.`,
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

  getVariations(faq) {
    return [
      `بر اساس اطلاعات ما، ${faq.jobTitle} ماهیانه ${faq.salary} ${faq.currency} درآمد دارد.`,
      `${faq.jobTitle} تقریباً ${faq.salary} ${faq.currency} در ماه درآمد دارد.`,
      `${faq.salary} ${faq.currency}/${faq.period.split(' ')[1]}`,
      `جبران خدمات ماهانه برای ${faq.jobTitle} ${faq.salary} ${faq.currency} است.`,
      `معمولاً ${faq.jobTitle}ها ${faq.salary} ${faq.currency} در ماه درآمد دارند.`,
    ];
  }

  addFaq(jobTitle, salary, currency = 'تومان', period = 'در ماه') {
    const job = jobTitle.toLowerCase().replace(/\s+/g, '');
    const aliases = [job, job + 's'];

    const newFaq = {
      id: this.nextId++,
      job,
      jobTitle,
      salary,
      currency,
      period,
      fact: `حقوق ${job} ${salary} ${currency} ${period} است`,
      aliases,
    };

    this.faqs.push(newFaq);
    this.saveFaqsToStorage();
    return newFaq;
  }

  deleteFaq(id) {
    this.faqs = this.faqs.filter(f => f.id !== id);
    this.saveFaqsToStorage();
  }

  updateFaq(id, jobTitle, salary, currency, period) {
    const faq = this.faqs.find(f => f.id === id);
    if (faq) {
      faq.jobTitle = jobTitle;
      faq.salary = salary;
      faq.currency = currency;
      faq.period = period;
      faq.fact = `حقوق ${faq.job} ${salary} ${currency} ${period} است`;
      this.saveFaqsToStorage();
    }
    return faq;
  }

  getAllFaqs() {
    return this.faqs;
  }

  saveFaqsToStorage() {
    localStorage.setItem('faqs_fa', JSON.stringify(this.faqs));
    localStorage.setItem('nextId_fa', this.nextId.toString());
  }

  loadFaqsFromStorage() {
    const stored = localStorage.getItem('faqs_fa');
    if (stored) {
      this.faqs = JSON.parse(stored);
    }
    const storedNextId = localStorage.getItem('nextId_fa');
    if (storedNextId) {
      this.nextId = parseInt(storedNextId);
    }
  }
}

export const faqEngine = new FAQEngine();
