const desktop = process.env.LHCI_FORM_FACTOR === 'desktop';

module.exports = {
  ci: {
    collect: {
      startServerCommand: 'python3 .github/scripts/serve.py',
      startServerReadyPattern: 'Serving HTTP',
      url: ['http://127.0.0.1:8080/', 'http://127.0.0.1:8080/en/'],
      numberOfRuns: 3,
      settings: desktop ? { preset: 'desktop' } : {},
    },
    assert: {
      assertions: {
        'categories:performance': ['error', { minScore: 0.95, aggregationMethod: 'median' }],
        'categories:accessibility': ['error', { minScore: 1 }],
        'categories:best-practices': ['error', { minScore: 1 }],
        // The public portfolio deliberately opts out of search indexing.
        'categories:seo': ['error', { minScore: 0.65 }],
        'document-title': 'error',
        'meta-description': 'error',
        'canonical': 'error',
        'hreflang': 'error',
        'image-alt': 'error',
        'errors-in-console': 'error',
      },
    },
    upload: {
      target: 'filesystem',
      outputDir: '.lighthouseci-reports/' + (desktop ? 'desktop' : 'mobile'),
    },
  },
};
