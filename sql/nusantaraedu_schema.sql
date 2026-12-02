-- ==============================================================================
-- NusantaraEdu Cloud — Amazon RDS MySQL Schema (nusantaraedu_db)
-- ==============================================================================
CREATE DATABASE IF NOT EXISTS nusantaraedu_db;
USE nusantaraedu_db;

CREATE TABLE IF NOT EXISTS exam_submissions (
    submission_id   VARCHAR(32) PRIMARY KEY,
    student_name    VARCHAR(120) NOT NULL,
    student_email   VARCHAR(150) NOT NULL,
    module_code     VARCHAR(40) NOT NULL,
    score_pct       INT NOT NULL,
    grade_status    VARCHAR(20) NOT NULL,
    attachment_name VARCHAR(200) DEFAULT '',
    served_by_ec2   VARCHAR(100) NOT NULL,
    submitted_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO exam_submissions (
    submission_id, student_name, student_email, module_code,
    score_pct, grade_status, attachment_name, served_by_ec2
) VALUES
('EDU-SUB-1001', 'Aulia Rahman', 'aulia@smkcloud.sch.id', 'AWS-IAAS-101', 92, 'PASSED', 'vpc_architecture.png', 'ip-10-40-11-24'),
('EDU-SUB-1002', 'Dimas Pratama', 'dimas@smkcloud.sch.id', 'AWS-ASG-202', 88, 'PASSED', 'asg_policy_proof.pdf', 'ip-10-40-12-19')
ON DUPLICATE KEY UPDATE score_pct=VALUES(score_pct);
