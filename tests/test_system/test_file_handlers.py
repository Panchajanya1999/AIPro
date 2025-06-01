# tests/test_system/test_file_handlers.py

"""
Tests for FileHandler class that handles reading and parsing of job descriptions and resumes.
"""

import pytest
from unittest.mock import patch, mock_open, MagicMock
import os

from system.file_handlers import FileHandler
from utils.validation import ValidationError


class TestFileHandler:
    """Test suite for FileHandler class"""
    
    @pytest.fixture
    def file_handler(self, mock_logger):
        """Create FileHandler instance with mocked logger"""
        return FileHandler(logger=mock_logger)
    
    # ===== Job Description Tests =====
    
    def test_read_job_description_success(self, file_handler, sample_jd):
        """Test successful reading of valid job description"""
        with patch("builtins.open", mock_open(read_data=sample_jd)):
            content, job_title = file_handler.read_job_description("jd.txt")
            
            assert job_title == "Python_Developer__Fresher_"  # Sanitized
            assert "We are seeking a motivated Python Developer" in content
            assert len(content) == len(sample_jd)
    
    def test_read_job_description_extract_title_patterns(self, file_handler):
        """Test job title extraction with different patterns"""
        test_cases = [
            ("Job Title: Senior Python Developer\nContent...", "Senior_Python_Developer"),
            ("JOB TITLE: Data Scientist\nContent...", "Data_Scientist"),
            ("job title:    DevOps Engineer   \nContent...", "DevOps_Engineer"),
            ("No job title here\nContent...", "Unknown"),
        ]
        
        for jd_content, expected_title in test_cases:
            # Add required sections to pass validation
            full_content = jd_content + "\nResponsibilities: Test\nRequired: Test\nSkills: Test"
            
            with patch("builtins.open", mock_open(read_data=full_content)):
                _, job_title = file_handler.read_job_description("jd.txt")
                assert job_title == expected_title
    
    def test_read_job_description_missing_sections(self, file_handler):
        """Test validation error when required sections are missing"""
        invalid_jd = """Job Title: Python Developer
        
        This job description is missing required sections.
        Just some random content here."""
        
        with patch("builtins.open", mock_open(read_data=invalid_jd)):
            with pytest.raises(ValidationError) as exc_info:
                file_handler.read_job_description("jd.txt")
            
            assert "missing sections" in str(exc_info.value).lower()
    
    def test_read_job_description_too_short(self, file_handler):
        """Test validation error when job description is too short"""
        short_jd = "Job Title: Dev\nShort"
        
        with patch("builtins.open", mock_open(read_data=short_jd)):
            with pytest.raises(ValidationError) as exc_info:
                file_handler.read_job_description("jd.txt")
            
            assert "too short" in str(exc_info.value).lower()
    
    def test_read_job_description_file_not_found(self, file_handler):
        """Test FileNotFoundError when job description file doesn't exist"""
        with patch("builtins.open", side_effect=FileNotFoundError):
            with pytest.raises(FileNotFoundError):
                file_handler.read_job_description("nonexistent.txt")
    
    def test_read_job_description_encoding_error(self, file_handler):
        """Test handling of encoding errors"""
        with patch("builtins.open", side_effect=UnicodeDecodeError('utf-8', b'', 0, 1, 'test')):
            with pytest.raises(UnicodeDecodeError):
                file_handler.read_job_description("bad_encoding.txt")
    
    # ===== Resume Tests =====
    
    @patch('pdfplumber.open')
    def test_read_resume_success(self, mock_pdf, file_handler, sample_resume):
        """Test successful reading of valid resume"""
        # Mock PDF pages
        mock_page = MagicMock()
        mock_page.extract_text.return_value = sample_resume
        mock_pdf.return_value.__enter__.return_value.pages = [mock_page]
        
        content, candidate_name = file_handler.read_resume("resume.pdf")
        
        assert candidate_name == "Rajesh_Kumar"  # Sanitized
        assert "Python Developer Fresher" in content
        assert "B.Tech in Computer Science" in content
    
    @patch('pdfplumber.open')
    def test_read_resume_multiple_pages(self, mock_pdf, file_handler):
        """Test reading resume with multiple pages"""
        # Mock multiple PDF pages
        page1_content = "John Doe\nPage 1 content"
        page2_content = "Page 2 content\nMore skills"
        
        mock_page1 = MagicMock()
        mock_page1.extract_text.return_value = page1_content
        mock_page2 = MagicMock()
        mock_page2.extract_text.return_value = page2_content
        
        mock_pdf.return_value.__enter__.return_value.pages = [mock_page1, mock_page2]
        
        content, candidate_name = file_handler.read_resume("resume.pdf")
        
        assert candidate_name == "John_Doe"
        assert "Page 1 content" in content
        assert "Page 2 content" in content
        assert len(content) == len(page1_content) + len(page2_content)
    
    @patch('pdfplumber.open')
    def test_read_resume_no_text_extracted(self, mock_pdf, file_handler):
        """Test error when no text can be extracted from PDF"""
        mock_page = MagicMock()
        mock_page.extract_text.return_value = None
        mock_pdf.return_value.__enter__.return_value.pages = [mock_page]
        
        with pytest.raises(ValueError) as exc_info:
            file_handler.read_resume("empty.pdf")
        
        assert "No text could be extracted" in str(exc_info.value)
    
    @patch('pdfplumber.open')
    def test_read_resume_invalid_candidate_name(self, mock_pdf, file_handler):
        """Test validation error with invalid candidate name"""
        resume_content = "123InvalidName\nSome resume content" + "x" * 100
        
        mock_page = MagicMock()
        mock_page.extract_text.return_value = resume_content
        mock_pdf.return_value.__enter__.return_value.pages = [mock_page]
        
        with pytest.raises(ValidationError) as exc_info:
            file_handler.read_resume("resume.pdf")
        
        assert "Invalid candidate name" in str(exc_info.value)
    
    def test_read_resume_file_not_found(self, file_handler):
        """Test FileNotFoundError when resume file doesn't exist"""
        with patch('pdfplumber.open', side_effect=FileNotFoundError):
            with pytest.raises(FileNotFoundError):
                file_handler.read_resume("nonexistent.pdf")
    
    # ===== Name Extraction Tests =====
    
    def test_extract_candidate_name_patterns(self, file_handler):
        """Test candidate name extraction with various patterns"""
        test_cases = [
            ("Name: John Doe\nExperience...", "John Doe"),
            ("Full Name: Jane Smith\nEducation...", "Jane Smith"),
            ("Candidate Name: Bob Johnson\nSkills...", "Bob Johnson"),
            ("MARIA GARCIA\nEmail: maria@example.com", "MARIA GARCIA"),
            ("Rajesh Kumar Singh\nMobile: 9876543210", "Rajesh Kumar Singh"),
            ("Dr. Alan Turing\nPhD in Computer Science", "Dr. Alan Turing"),
            ("NoNamePatternHere@#$%", "Unknown"),
            ("", "Unknown"),
        ]
        
        for text, expected_name in test_cases:
            extracted_name = file_handler._extract_candidate_name(text)
            assert extracted_name == expected_name
    
    def test_extract_candidate_name_with_special_chars(self, file_handler):
        """Test name extraction with special characters"""
        test_cases = [
            ("Jean-Pierre Dupont\nDeveloper", "Jean-Pierre Dupont"),
            ("Mary O'Brien\nEngineer", "Mary O'Brien"),
            ("José María González", "José María González"),
        ]
        
        for text, expected_name in test_cases:
            extracted_name = file_handler._extract_candidate_name(text)
            assert extracted_name == expected_name
    
    # ===== Utility Method Tests =====
    
    def test_validate_file_exists_true(self, file_handler, temp_dir):
        """Test file existence validation when file exists"""
        test_file = os.path.join(temp_dir, "test.txt")
        with open(test_file, 'w') as f:
            f.write("test")
        
        assert file_handler.validate_file_exists(test_file) is True
    
    def test_validate_file_exists_false(self, file_handler):
        """Test file existence validation when file doesn't exist"""
        assert file_handler.validate_file_exists("nonexistent.txt") is False
    
    def test_read_text_file_success(self, file_handler):
        """Test generic text file reading"""
        content = "This is test content\nWith multiple lines"
        
        with patch("builtins.open", mock_open(read_data=content)):
            result = file_handler.read_text_file("test.txt")
            assert result == content
    
    def test_read_text_file_not_found(self, file_handler):
        """Test FileNotFoundError in generic text file reading"""
        with patch("builtins.open", side_effect=FileNotFoundError):
            with pytest.raises(FileNotFoundError):
                file_handler.read_text_file("nonexistent.txt")
    
    # ===== Edge Cases =====
    
    def test_job_description_with_unicode(self, file_handler):
        """Test handling of Unicode characters in job description"""
        unicode_jd = """Job Title: Python Developer
        
        Responsibilities:
        - Work with international teams 🌍
        - Handle UTF-8 data (é, ñ, 中文)
        
        Required Skills:
        - Python proficiency
        
        Requirements:
        - Bachelor's degree"""
        
        with patch("builtins.open", mock_open(read_data=unicode_jd)):
            content, job_title = file_handler.read_job_description("jd.txt")
            assert "🌍" in content
            assert "中文" in content
    
    @patch('pdfplumber.open')
    def test_resume_with_mixed_content(self, mock_pdf, file_handler):
        """Test resume with mixed valid and invalid content"""
        resume_content = """John Doe
        
        Some text with numbers: 12345
        Email: john@example.com
        Phone: (555) 123-4567
        
        Experience with special chars: C++, C#, .NET
        """ + "x" * 100  # Ensure minimum length
        
        mock_page = MagicMock()
        mock_page.extract_text.return_value = resume_content
        mock_pdf.return_value.__enter__.return_value.pages = [mock_page]
        
        content, candidate_name = file_handler.read_resume("resume.pdf")
        assert candidate_name == "John_Doe"
        assert "C++, C#, .NET" in content
