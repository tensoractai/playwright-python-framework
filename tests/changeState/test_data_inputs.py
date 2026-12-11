class test_data_inputs:
    # Company & User Provisioning Inputs
    company_name = "AUT_Company_{i}"
    legal_name = "AUT New Company Legal"
    email_domain = "autcompany.com"
    default_password = "AUT_Password@123"
    updated_new_password = "AutomationTest@123"

    company_admin_name = "AUT Company Admin"
    company_admin_email = "admin1{i}@autcompany.com"
    company_admin_password = "AUT_Password@123"

    annotator_1_name = "AUT Annotator 1"
    annotator_1_email = "annotator1{i}@autcompany.com"
    annotator_1_password = "AUT_Password@123"

    annotator_2_name = "AUT Annotator 2"
    annotator_2_email = "annotator2{i}@autcompany.com"
    annotator_2_password = "AUT_Password@123"

    reviewer_1_name = "AUT Reviewer 1"
    reviewer_1_email = "reviewer1{i}@autcompany.com"
    reviewer_1_password = "AUT_Password@123"

    reviewer_2_name = "AUT Reviewer 2"
    reviewer_2_email = "reviewer2{i}@autcompany.com"
    reviewer_2_password = "AUT_Password@123"

    # Runtime getters for dynamic company name and user emails
    @classmethod
    def get_company_name(cls, helpers=None):
        if helpers:
            val = helpers.get_runtime_data("created_company_name")
            if val:
                return val
        return cls.company_name.format(i=1) if "{i}" in cls.company_name else cls.company_name

    @classmethod
    def get_company_admin_email(cls, helpers=None):
        if helpers:
            val = helpers.get_runtime_data("created_company_admin_email")
            if val:
                return val
        return cls.company_admin_email.format(i=1) if "{i}" in cls.company_admin_email else cls.company_admin_email

    @classmethod
    def get_annotator_1_email(cls, helpers=None):
        if helpers:
            val = helpers.get_runtime_data("created_annotator_1_email")
            if val:
                return val
        return cls.annotator_1_email.format(i=1) if "{i}" in cls.annotator_1_email else cls.annotator_1_email

    @classmethod
    def get_annotator_2_email(cls, helpers=None):
        if helpers:
            val = helpers.get_runtime_data("created_annotator_2_email")
            if val:
                return val
        return cls.annotator_2_email.format(i=1) if "{i}" in cls.annotator_2_email else cls.annotator_2_email

    @classmethod
    def get_reviewer_1_email(cls, helpers=None):
        if helpers:
            val = helpers.get_runtime_data("created_reviewer_1_email")
            if val:
                return val
        return cls.reviewer_1_email.format(i=1) if "{i}" in cls.reviewer_1_email else cls.reviewer_1_email

    @classmethod
    def get_reviewer_2_email(cls, helpers=None):
        if helpers:
            val = helpers.get_runtime_data("created_reviewer_2_email")
            if val:
                return val
        return cls.reviewer_2_email.format(i=1) if "{i}" in cls.reviewer_2_email else cls.reviewer_2_email

    Dataset_changeState = "DS_ChangeState_{i}"
    Dataset_changeState_Type = "Image"
    Dataset_Files = ["image/Testing Image.jpg"]
    Template_changeState = "Template_ChangeState_{i}"
    Template_Image = ["template/Image Template.zip"]
    workflow_Name = "WF_ChangeState_{i}"
    workflow_Nodes = ["Start", "Annotate", "Review", "Annotate", "Review", "Complete"]
    project_Name  = "Project_ChangeState_{i}"

    Dataset_changeState_02 = "DS_ChangeState_{i}"
    Template_changeState_02 = "Template_ChangeState_{i}"
    workflow_Name_02 = "WF_ChangeState_{i}"
    project_Name_02  = "Project_ChangeState_{i}"
    Dataset_changeState_Type_02 = "Image"
    Dataset_Files_02 = ["image/Testing Image.jpg"]
    Template_Image_02 = ["template/Image Template.zip"]
    workflow_Nodes_02 = ["Start", "Annotate", "Review", "Review", "Complete"]

    Dataset_changeState_03 = "DS_ChangeState_{i}"
    Template_changeState_03 = "Template_ChangeState_{i}"
    workflow_Name_03 = "WF_ChangeState_{i}"
    project_Name_03  = "Project_ChangeState_{i}"
    Dataset_changeState_Type_03 = "Image"
    Dataset_Files_03 = ["image/Testing Image.jpg"]
    Template_Image_03 = ["template/Image Template.zip"]
    workflow_Nodes_03 = ["Start", "Annotate", "Review", "Review", "Complete"]
