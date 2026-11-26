<?php

declare(strict_types=1);

namespace {
    require_once __DIR__ . '/../../../data/web/inc/functions.inc.php';
}

namespace Mailcow\Tests\Core {
    use PHPUnit\Framework\Attributes\DataProvider;
    use PHPUnit\Framework\TestCase;

    class BaseUrlTest extends TestCase
    {
        private array $server;
        private string|false $mailcowHostname;
        private string|false $additionalServerNames;

        protected function setUp(): void
        {
            $this->server = $_SERVER;
            $this->mailcowHostname = getenv('MAILCOW_HOSTNAME');
            $this->additionalServerNames = getenv('ADDITIONAL_SERVER_NAMES');
            putenv('MAILCOW_HOSTNAME=mail.example.org');
            putenv('ADDITIONAL_SERVER_NAMES');
            $_SERVER['SERVER_NAME'] = 'Mail.Example.org';
        }

        protected function tearDown(): void
        {
            $_SERVER = $this->server;
            $this->restoreEnvironment('MAILCOW_HOSTNAME', $this->mailcowHostname);
            $this->restoreEnvironment('ADDITIONAL_SERVER_NAMES', $this->additionalServerNames);
        }

        public static function portMatrix(): array
        {
            return [
                'standard HTTPS port' => ['https', '443', 'https://mail.example.org'],
                'standard HTTP port' => ['http', '80', 'http://mail.example.org'],
                'non-standard HTTPS port' => ['https', '8443', 'https://mail.example.org:8443'],
                'non-standard HTTP port' => ['http', '8080', 'http://mail.example.org:8080'],
            ];
        }

        #[DataProvider('portMatrix')]
        public function testOnlyNonStandardPortsAreIncluded(string $protocol, string $port, string $expected): void
        {
            $_SERVER['SERVER_PORT'] = $port;

            $this->assertSame($expected, getBaseURL($protocol));
        }

        public function testDetectedHttpsRetainsNonStandardPort(): void
        {
            $_SERVER['HTTPS'] = 'on';
            $_SERVER['SERVER_PORT'] = '8443';

            $this->assertSame('https://mail.example.org:8443', getBaseURL());
        }

        private function restoreEnvironment(string $name, string|false $value): void
        {
            putenv($value === false ? $name : $name . '=' . $value);
        }
    }
}
